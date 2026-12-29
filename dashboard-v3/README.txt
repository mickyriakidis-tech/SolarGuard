SOLARGUARD - HOW TO RUN IT

Run solarguard_full.py (in PyCharm: right-click it, then Run).
Keep the names of all files and folders.

  solarguard_full.py   the program you run
  sgcore/              rules, models, live data and the local server
  web/                 the page and the globe
  addons/              the additions, each in its own file (optional)

First time:  pip install numpy pillow requests
Check:       python solarguard_full.py --test      (39 lines must say PASS)

Add your own city: write one more line in addons/aerospace_places.txt
