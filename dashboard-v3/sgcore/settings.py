"""Settings and small helpers used by every other file."""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
import math
import random
import re
import sys
import threading
import time
import traceback
import unittest
import urllib.request
import webbrowser
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import numpy as np
except ImportError:
    sys.exit("SolarGuard needs numpy. In the PyCharm terminal run:  pip install numpy")

PORT = 8765                      # the next free port is used if this one is busy
OPEN_BROWSER = True
TRAIN_YEARS = (2023, 2024)       # NASA OMNI years used for training and testing
SEED = 42

HERE = Path(__file__).resolve().parents[1]
DATA_DIR = HERE / "solarguard_data"
AUDIT_FILE = DATA_DIR / "solarguard_audit.csv"
MODEL_VERSION = 1                # raise this number to train again

NOAA_WIND = "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json"
NOAA_MAG = "https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json"
NOAA_KP = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
NOAA_DST = "https://services.swpc.noaa.gov/products/kyoto-dst.json"
OMNI_URLS = ("https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_{year}.dat",
             "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/extended/omni2_{year}.dat")

LOG: list[tuple[str, str]] = []


def log(message: str) -> None:
    stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
    LOG.append((stamp, message))
    del LOG[:-60]
    print(f"[{stamp}] {message}", flush=True)


def clamp(x, low, high):
    return max(low, min(high, x))


def number(x):
    """Return a finite float, or None for anything missing or invalid."""
    if x is None or isinstance(x, bool):
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def download(url: str, timeout: int = 30) -> bytes:
    headers = {"User-Agent": "SolarGuard-Research/2.0"}
    try:
        import requests
    except ImportError:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            return r.read()
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.content


def parse_time(text):
    try:
        t = datetime.fromisoformat(str(text).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def in_range(x, low, high):
    x = number(x)
    return x if x is not None and low <= x <= high else None


def mean(values):
    values = [x for x in values if x is not None]
    return sum(values) / len(values) if values else None


def spread(values):
    values = [x for x in values if x is not None]
    if len(values) < 3:
        return None
    m = sum(values) / len(values)
    return math.sqrt(sum((x - m) ** 2 for x in values) / len(values))


def clean(x):
    """Make values safe for JSON (no NaN, no numpy types)."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return clean(x.tolist())
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(x) else None
    return x
