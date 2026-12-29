"""Loads the files in addons/ and joins their data."""
from sgcore.settings import *

class Addons:
    """Loads addons/*.py, runs each in its own thread and joins their data.

    An addition may define:
      TITLE            its name
      REFRESH          minutes between updates, or None to build only once
      build(sg)        collects its data and returns a dictionary
      ACTIONS          {"name": function(sg, args)} the page may call
      check(sg)        [[test name, True or False], ...]
    `sg` is this program, so an addition can use all of its functions.
    """

    def __init__(self):
        self.folder, self.data_dir = HERE / "addons", DATA_DIR / "addons"
        self.program = None          # set by solarguard_full.py
        self.modules, self.state, self.lock = {}, {}, threading.Lock()

    @property
    def files(self):
        path = self.data_dir / "files"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def start(self):
        for path in sorted(self.folder.glob("[!_]*.py")):
            name = path.stem
            entry = self.state[name] = {"title": name, "status": "Waiting", "updated": None, "error": None, "data": None}
            try:
                spec = importlib.util.spec_from_file_location("sg_addon_" + name, path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            except Exception as error:
                traceback.print_exc()
                entry.update(status="Failed", error=f"{type(error).__name__}: {error}")
                continue
            self.modules[name] = module
            entry["title"] = getattr(module, "TITLE", name)
            if not hasattr(module, "build"):
                entry["status"] = "Ready"
                continue
            try:
                saved = json.loads((self.data_dir / f"{name}.json").read_text(encoding="utf-8"))
                if saved.get("version") == getattr(module, "VERSION", 1):
                    entry.update(data=saved["data"], updated=saved["updated"], status="Ready (saved data)")
            except (OSError, ValueError, KeyError):
                pass
            threading.Thread(target=self.run, args=(name, module, entry), daemon=True).start()
        if self.modules:
            log(f"Additions loaded: {', '.join(self.modules)}")

    def run(self, name, module, entry):
        refresh = getattr(module, "REFRESH", None)
        if entry["updated"]:
            if refresh is None:
                return self.merge()
            age = (datetime.now(timezone.utc) - parse_time(entry["updated"])).total_seconds()
            time.sleep(max(0, refresh * 60 - age))
        while True:
            wait = refresh
            try:
                entry["status"] = "Updating"
                self.save(name, module, entry, module.build(self.program))
            except Exception as error:
                message = ("Could not connect. Check the internet connection." if isinstance(error, OSError)
                           else str(error)[:200] or type(error).__name__)
                if entry["error"] != message:
                    log(f"{entry['title']}: {message}")
                entry.update(status="Using saved data" if entry["data"] else "Not available", error=message)
                wait = 5
            if wait is None:
                return
            time.sleep(wait * 60)

    def save(self, name, module, entry, data):
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        entry.update(data=clean(data), updated=now, status="Ready", error=None)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / f"{name}.json").write_text(json.dumps(
            {"version": getattr(module, "VERSION", 1), "updated": now, "data": entry["data"]}), encoding="utf-8")
        self.merge()

    def merge(self):
        """Join the data of every addition into one file."""
        with self.lock:
            joined = {"created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      "additions": {k: {q: v[q] for q in ("title", "updated", "error", "data")} for k, v in self.state.items()}}
            temp = DATA_DIR / "merged_data.tmp"
            temp.write_text(json.dumps(joined, indent=1), encoding="utf-8")
            temp.replace(DATA_DIR / "merged_data.json")

    def act(self, name, action, args):
        function = getattr(self.modules.get(name), "ACTIONS", {}).get(action)
        if function is None:
            raise ValueError("Unknown addition or action")
        return function(self.program, args if isinstance(args, dict) else {})

    def data(self, name):
        return (self.state.get(name) or {}).get("data")

    def checks(self):
        out = []
        for name, module in self.modules.items():
            if hasattr(module, "check"):
                try:
                    out += [[label, bool(ok), ""] for label, ok in module.check(self.program)]
                except Exception as error:
                    out.append([f"{self.state[name]['title']}: checks", False, f"{type(error).__name__}: {error}"])
        return out

    def script(self):
        return "\n".join(q.read_text(encoding="utf-8") for q in sorted(self.folder.glob("pages_*.js")))


ADDONS = Addons()
