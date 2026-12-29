"""Training data: NASA OMNI measurements, or synthetic data if offline."""
from sgcore.settings import *
from sgcore.physics import *

# OMNI2 word numbers (from 1) and fill values: Bt 9, Bz GSM 17, density 24, speed 25, Kp*10 39, Dst 41
OMNI_WORDS = {"v": (25, 9999), "n": (24, 999.9), "bz": (17, 999.9), "bt": (9, 999.9), "dst": (41, 99999), "kp": (39, 99)}


def parse_omni(text: str) -> dict:
    out = {k: [] for k in OMNI_WORDS}
    for line in text.splitlines():
        w = line.split()
        if len(w) < 41:
            continue
        for k, (i, fill) in OMNI_WORDS.items():
            x = float(w[i - 1])
            out[k].append(math.nan if x >= fill * 0.999 else x)
    data = {k: np.array(x) for k, x in out.items()}
    data["kp"] = data["kp"] / 10
    if not len(data["v"]) or not np.nanmean(data["v"]) > 200:
        raise ValueError("The OMNI file could not be read")
    return data


def load_omni(years=None):
    DATA_DIR.mkdir(exist_ok=True)
    parts = []
    for year in years or TRAIN_YEARS:
        path = DATA_DIR / f"omni2_{year}.dat"
        if not path.exists():
            log(f"Models: Downloading NASA OMNI {year}")
            for i, url in enumerate(OMNI_URLS):
                try:
                    raw = download(url.format(year=year), timeout=120)
                    parse_omni(raw.decode("ascii", "replace"))      # check before saving
                    path.write_bytes(raw)
                    break
                except Exception:
                    if i == len(OMNI_URLS) - 1:
                        raise
        parts.append(parse_omni(path.read_text(encoding="ascii", errors="replace")))
    return {k: np.concatenate([p[k] for p in parts]) for k in OMNI_WORDS}


def synthetic_data(days=300, seed=20261228):
    """Made-up solar wind. Dst follows a modified O'Brien-McPherron equation."""
    rng = np.random.default_rng(seed)
    T = 24 * days
    t = np.arange(T)

    def ar(phi, sd):
        x, e = np.zeros(T), rng.normal(0, sd * math.sqrt(1 - phi ** 2), T)
        for i in range(1, T):
            x[i] = phi * x[i - 1] + e[i]
        return x
    v = 395 + 35 * ar(.985, 1) + 110 * np.maximum(0, np.sin(2 * np.pi * t / 216 + .6)) ** 3
    n, bz, by = np.exp(np.log(5.5) + .4 * ar(.95, 1)), 2.4 * ar(.86, 1), 3.6 * ar(.93, 1)
    k = 60
    while k < T - 60:
        a, d, sign = t - k, int(rng.uniform(14, 30)), rng.choice([-1, 1], p=[.6, .4])
        v += np.where(a >= 0, rng.uniform(80, 380) * np.exp(-np.maximum(a, 0) / 34), 0)
        n *= 1 + np.where((a >= 0) & (a < 7), rng.uniform(1, 3.2), 0)
        cloud, b = (a >= 5) & (a < 5 + d), rng.uniform(5, 21)
        bz += np.where(cloud, sign * b * np.cos(np.pi * (a - 5) / d), 0)
        by += np.where(cloud, b * .7 * np.sin(np.pi * (a - 5) / d), 0)
        k += int(rng.gamma(2.2, 95) + 40)
    v = np.clip(v, 270, 1000)
    ey, D = v * np.maximum(-bz, 0) * 1e-3, np.zeros(T)
    for i in range(1, T):
        e = ey[i - 1]
        q = -4.4 * (e - .49) * 1.12 / (1 + e / 22) if e > .49 else 0
        D[i] = D[i - 1] + q - D[i - 1] / (2.4 * math.exp(9.74 / (4.69 + e)) * (.72 if D[i - 1] < -70 else 1.05))
    kp = np.array([estimate_kp(v[i], n[i], by[i], bz[i]) for i in range(T)])
    kp = np.clip(np.convolve(kp, np.ones(3) / 3, "same") + rng.normal(0, .5, T), 0, 9)
    return {"v": v, "n": n, "bz": bz, "bt": np.hypot(bz, by) + .3, "kp": kp,
            "dst": D + 7.26 * np.sqrt(dynamic_pressure(n, v)) - 11 + 3 * ar(.7, 1)}


def fill_short_gaps(x, limit=6):
    """Linear interpolation over gaps of up to `limit` hours. Longer gaps stay missing."""
    x, bad = x.copy(), np.isnan(x)
    i = 0
    while i < len(x):
        if bad[i]:
            j = i
            while j < len(x) and bad[j]:
                j += 1
            if i > 0 and j < len(x) and j - i <= limit:
                x[i:j] = np.linspace(x[i - 1], x[j], j - i + 2)[1:-1]
            i = j
        i += 1
    return x
