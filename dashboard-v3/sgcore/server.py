"""The local web server."""
from sgcore.settings import *
from sgcore.addon_loader import ADDONS
from sgcore.assistant import ask
from sgcore.decision import *
from sgcore.evaluate import *
from sgcore.experiments import *
from sgcore.live_feed import FEED
from sgcore.self_tests import run_tests
from sgcore.trainer import TRAINER
from sgcore.twin import *

DRAWING = threading.Lock()
PARTS = ("charts.js", "pages_weather.js", "pages_models.js", "shell.js", "globe.js")


def page():
    """Join index.html with the script files in web/ and the pages of the additions."""
    web = HERE / "web"
    script = "\n".join((web / name).read_text(encoding="utf-8") for name in PARTS)
    script = script.replace("/*ADDONS*/", ADDONS.script())
    return (web / "index.html").read_text(encoding="utf-8").replace("/*SCRIPT*/", script)


def globe_picture(name):
    path = DATA_DIR / name
    with DRAWING:
        if not path.exists():
            log("Drawing the globe pictures (only once)")
            from sgcore.make_globe import make
            make()
    return path.read_bytes()


def feed_payload(force=False):
    live = FEED.get(force)
    return {**live, "model": TRAINER.live_forecast(live["hourly"]) if live["hourly"] else None}


def status_payload():
    return {"training": TRAINER.status, "error": TRAINER.error, "ready": TRAINER.results is not None,
            "log": LOG[-14:]}


class Handler(BaseHTTPRequestHandler):
    server_version = "SolarGuard"

    def log_message(self, *args):
        pass

    def send(self, body, kind="application/json", code=200):
        if not isinstance(body, bytes):
            body = json.dumps(clean(body), allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + ("; charset=utf-8" if "text" in kind or "json" in kind else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        """Only this computer may use the app, and only from its own page."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        origin = self.headers.get("Origin")
        return host in ("127.0.0.1", "localhost") and (
            not origin or origin == f"http://{self.headers.get('Host')}")

    def route(self, action):
        try:
            if not self.local():
                return self.send({"error": "Not allowed"}, code=403)
            action()
        except (BrokenPipeError, ConnectionError):
            pass
        except Exception as error:
            traceback.print_exc()
            log(f"Error: {type(error).__name__}: {error}")
            self.send({"error": f"{type(error).__name__}: {error}"}, code=500)

    def do_GET(self):
        self.route(self.get)

    def do_POST(self):
        self.route(self.post)

    def get(self):
        path = self.path.split("?")[0]
        if path == "/":
            self.send(page().encode("utf-8"), "text/html")
        elif path in ("/earth.jpg", "/night.jpg"):
            try:
                self.send(globe_picture(path[1:]), "image/jpeg")
            except ImportError:
                log("The globe needs Pillow. Run:  pip install pillow")
                self.send({"error": "Pillow is not installed"}, code=404)
        elif path == "/api/start":
            self.send({"scenarios": SCENARIOS, "status": status_payload(), "audit": read_audit(), "fleet": simulate_fleet(),
                       "bench": benchmark(), "robust": robustness(), "trust": confidence_experiment()})
        elif path == "/api/live":
            self.send(feed_payload("force" in self.path))
        elif path == "/api/status":
            self.send(status_payload())
        elif path == "/api/results":
            self.send(TRAINER.results)
        elif path == "/api/tests":
            self.send(run_tests() + ADDONS.checks())
        elif path == "/api/addons":
            self.send(ADDONS.state)
        elif re.fullmatch(r"/files/[A-Za-z0-9_-]+\.(jpg|pdf)", path):
            file = ADDONS.files / path[7:]
            if file.is_file():
                self.send(file.read_bytes(), "image/jpeg" if path.endswith("jpg") else "application/pdf")
            else:
                self.send({"error": "Not found"}, code=404)
        else:
            self.send({"error": "Not found"}, code=404)

    def post(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 100_000:
            return self.send({"error": "Request too large"}, code=413)
        body = json.loads(self.rfile.read(length) or b"{}")
        state = body.get("state") or {}
        if self.path == "/api/evaluate":
            self.send(evaluate(state))
        elif self.path == "/api/ask":
            self.send(ask(str(body.get("question", "")), state))
        elif self.path == "/api/decision":
            status = body.get("status")
            if status not in ("APPROVED", "REJECTED", "REVIEW_REQUIRED"):
                return self.send({"error": "Invalid status"}, code=400)
            self.send(record_decision(state, status))
        elif self.path == "/api/addon":
            self.send(ADDONS.act(body.get("name"), body.get("action"), body.get("args")))
        else:
            self.send({"error": "Not found"}, code=404)


def make_server():
    for port in [*range(PORT, PORT + 20), 0]:
        try:
            return ThreadingHTTPServer(("127.0.0.1", port), Handler)
        except OSError:
            continue
    raise SystemExit("No free port was found.")
