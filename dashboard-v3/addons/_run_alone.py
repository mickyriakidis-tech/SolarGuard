"""Lets you run one addition by itself, for example:  python addons/satellite.py"""
import importlib.util
import json
import sys
from pathlib import Path


def run(file):
    root = Path(file).resolve().parents[1]
    sys.path.insert(0, str(root))
    import solarguard_full as sg
    path = Path(file)
    spec = importlib.util.spec_from_file_location("sg_addon_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    entry = sg.ADDONS.state[path.stem] = {"title": module.TITLE, "status": "", "updated": None, "error": None, "data": None}
    data = module.build(sg)
    sg.ADDONS.modules[path.stem] = module
    sg.ADDONS.data_dir.mkdir(parents=True, exist_ok=True)
    entry["data"] = sg.clean(data)
    out = sg.ADDONS.data_dir / f"{path.stem}.json"
    now = sg.datetime.now(sg.timezone.utc).isoformat(timespec="seconds")
    out.write_text(json.dumps({"version": getattr(module, "VERSION", 1), "updated": now, "data": entry["data"]}), encoding="utf-8")
    print(json.dumps(entry["data"], indent=1)[:1500])
    print("\nSaved:", out)
