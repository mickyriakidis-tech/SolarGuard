"""
SolarGuard: main program. Run this file.
Research prototype. It does not control real spacecraft.

Needs:  pip install numpy pillow requests
"""
from sgcore.settings import *
from sgcore.physics import *
from sgcore.decision import *
from sgcore.twin import *
from sgcore.live_feed import *
from sgcore.models import *
from sgcore.training_data import *
from sgcore.trainer import *
from sgcore.evaluate import *
from sgcore.experiments import *
from sgcore.assistant import *
from sgcore.self_tests import *
from sgcore.addon_loader import *
from sgcore.server import *

ADDONS.program = sys.modules[__name__]       # the additions can use everything above


def main():
    if "--test" in sys.argv:
        failed = 0
        ADDONS.start()
        for name, ok, detail in run_tests() + ADDONS.checks():
            print("PASS" if ok else "FAIL", name, detail)
            failed += not ok
        raise SystemExit(1 if failed else 0)
    server = make_server()
    url = f"http://127.0.0.1:{server.server_address[1]}"
    TRAINER.start()
    ADDONS.start()
    print("=" * 62 + f"\n  SolarGuard is running:  {url}\n  Stop it with the red square in PyCharm (or Ctrl+C).\n" + "=" * 62, flush=True)
    if OPEN_BROWSER:
        threading.Timer(.8, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("SolarGuard stopped.")


if __name__ == "__main__":
    main()
