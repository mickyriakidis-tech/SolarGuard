SOLARGUARD - ΟΔΗΓΙΕΣ ΓΙΑ ΑΝΤΙΓΡΑΦΗ

Φτιάξε στο PyCharm έναν φάκελο SolarGuard και μέσα του τους φακέλους sgcore, web και addons.
Κράτα ακριβώς τα ίδια ονόματα αρχείων.

SolarGuard/
  solarguard_full.py      <- αυτό τρέχεις
  sgcore/   settings.py  physics.py  decision.py  twin.py  live_feed.py  training_data.py
            models.py  trainer.py  evaluate.py  experiments.py  assistant.py
            self_tests.py  addon_loader.py  server.py  make_globe.py
  web/      index.html  charts.js  pages_weather.js  pages_models.js  shell.js  globe.js
  addons/   storm_replay.py  cme_catalog.py  live_sun.py  satellite.py  storm_damage.py
            forecast_journal.py  mission_report.py  verification.py  _run_alone.py
            pages_1.js  pages_2.js  pages_3.js  pages_4.js  pages_5.js  pages_6.js
            safe_gate.py  specialist.py  my_satellites.py

Terminal:   pip install numpy pillow requests
Έλεγχος:    python solarguard_full.py --test      (πρέπει να γράψει PASS σε 38 γραμμές)
Εκκίνηση:   δεξί κλικ στο solarguard_full.py και Run

Ο φάκελος addons είναι προαιρετικός: το πρόγραμμα τρέχει και χωρίς αυτόν.
