"""Trains, tests and saves every model. Also runs the live model forecast."""
from sgcore.settings import *
from sgcore.models import *
from sgcore.training_data import *

DST_MODELS = ("Ridge", "Physics", "CNN", "Hybrid")


class Trainer:
    """Trains every model once in the background and keeps the result on disk."""

    def __init__(self):
        self.status, self.results, self.models, self.error = "Waiting", None, None, None
        self.busy = False

    def say(self, text):
        self.status = text
        log("Models: " + text)

    def cache_file(self, real):
        name = "omni_" + "_".join(map(str, TRAIN_YEARS)) if real else "synthetic"
        return DATA_DIR / f"models_{name}_v{MODEL_VERSION}.json"

    def start(self):
        if not self.busy:
            self.busy = True
            threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            if self.restore(self.cache_file(True)):
                return
            try:
                data, real = load_omni(), True
            except Exception as error:
                log(f"NASA OMNI not available ({type(error).__name__}). Using synthetic data.")
                if self.restore(self.cache_file(False)):
                    return
                data, real = synthetic_data(), False
            self.train(data, real)
        except Exception as error:
            traceback.print_exc()
            self.error = f"{type(error).__name__}: {error}"
            self.status = "Training failed"
        finally:
            self.busy = False

    def restore(self, path):
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.models = {k: self.unpack(v) if k in ("cnn", "hyb", "cls") else
                           (np.array(v) if isinstance(v, list) else v) for k, v in saved["models"].items()}
            self.results = saved["results"]
            self.say("Ready (saved results)")
            return True
        except (OSError, ValueError, KeyError):
            return False

    @staticmethod
    def pack(nets):
        return [{"o": n.outputs, "m": n.mean, "s": n.std, "p": [p.tolist() for p in n.params]} for n in nets]

    @staticmethod
    def unpack(items):
        nets = []
        for x in items:
            net = CNN1D(x["o"])
            net.mean, net.std, net.params = x["m"], x["s"], [np.array(p) for p in x["p"]]
            nets.append(net)
        return nets

    def windows(self, X, idx):
        m = self.models
        return np.stack([(X[idx - j] - m["mu"]) / m["sd"] for j in range(WINDOW - 1, -1, -1)], 1)

    def predict_all(self, X, idx):
        w, m, p = self.windows(X, idx), self.models, physics_ahead(X, idx)
        flat = np.concatenate([w.reshape(len(idx), -1), np.ones((len(idx), 1))], 1)
        return {"Persistence": X[idx, 4], "Ridge": flat @ m["ridge"], "Physics": p,
                "CNN": np.mean([n.predict(w) for n in m["cnn"]], 0),
                "Hybrid": p + np.mean([n.predict(w) for n in m["hyb"]], 0)}

    def train(self, data, real):
        self.say("Preparing data")
        X = np.stack([fill_short_gaps(data[k]) for k in FEATURES], 1)
        kp, y = data["kp"], X[:, 4]
        T = len(X)
        gaps = np.concatenate([[0], np.cumsum(np.isnan(X).any(1))])
        idx = np.arange(WINDOW - 1, T - HORIZON)
        idx = idx[(gaps[idx + 1] - gaps[idx - WINDOW + 1] == 0) & ~np.isnan(data["dst"][idx + HORIZON])
                  & ~np.isnan(kp[idx + HORIZON])]
        a, b = int(T * .6), int(T * .8)          # split in time order, with a gap between parts
        tr, va, te = idx[idx < a - HORIZON], idx[(idx >= a + WINDOW) & (idx < b - HORIZON)], idx[idx >= b + WINDOW]
        self.models = {"mu": np.nanmean(X[:a], 0), "sd": np.nanstd(X[:a], 0)}
        wt, wv, we = (self.windows(X, i) for i in (tr, va, te))
        pt, pv, pe = (physics_ahead(X, i) for i in (tr, va, te))
        yt, yv, ye = y[tr + HORIZON], y[va + HORIZON], y[te + HORIZON]

        flat = np.concatenate([wt.reshape(len(tr), -1), np.ones((len(tr), 1))], 1)
        reg = 3.0 * np.eye(flat.shape[1])
        reg[-1, -1] = 0
        self.models["ridge"] = np.linalg.solve(flat.T @ flat + reg, flat.T @ yt)
        self.models["cnn"], self.models["hyb"] = [], []
        for i in range(3):
            self.say(f"Training CNN {i + 1} of 3")
            self.models["cnn"].append(CNN1D(1, i).fit(wt, yt, wv, yv))
        for i in range(3):
            self.say(f"Training hybrid model {i + 1} of 3")
            self.models["hyb"].append(CNN1D(1, 10 + i).fit(wt, yt - pt, wv, yv - pv))

        # Classifier: the label is the Kp observed three hours later, not a rule on the inputs.
        self.say("Training the Kp classifier")
        label = lambda i: np.digitize(kp[i], [2.99, 4.99])
        ct, cv, ce = (label(i + HORIZON) for i in (tr, va, te))
        counts = np.bincount(ct, minlength=3)
        weights = (counts.sum() / (3 * np.maximum(counts, 1))) ** .5
        clf = CNN1D(3, 21).fit(wt, ct, wv, cv, weights=weights)
        self.models["cls"] = [clf]
        now_kp = np.where(np.isnan(kp[te]), 0, kp[te])
        cls = {"cnn": class_metrics(clf.predict(we).argmax(1), ce),
               "same": class_metrics(np.digitize(now_kp, [2.99, 4.99]), ce),
               "major": class_metrics(np.full(len(ce), counts.argmax()), ce),
               "counts": np.bincount(ce, minlength=3).tolist(), "train": counts.tolist()}

        self.say("Testing the models")
        Pv, Pe = self.predict_all(X, va), self.predict_all(X, te)
        models = {k: dst_metrics(p, ye) for k, p in Pe.items()}
        models["CNN"]["seeds"] = [dst_metrics(n.predict(we), ye)["rmse"] for n in self.models["cnn"]]
        models["Hybrid"]["seeds"] = [dst_metrics(pe + n.predict(we), ye)["rmse"] for n in self.models["hyb"]]

        # Intervals: calibrated on validation data, wider when the models disagree.
        disagree = lambda P: np.std([P[k] for k in DST_MODELS], 0)
        scale_v, scale_e = 3 + disagree(Pv), 3 + disagree(Pe)
        err_v, err_e, storm = np.abs(yv - Pv["Hybrid"]), np.abs(ye - Pe["Hybrid"]), ye <= -50
        cal = []
        for q in (.5, .6, .7, .8, .9, .95):
            z, fixed = np.quantile(err_v / scale_v, q), np.quantile(err_v, q)
            hit, hit_fixed = err_e <= z * scale_e, err_e <= fixed
            cal.append([q, float(hit.mean()), float(hit_fixed.mean()),
                        float(hit[storm].mean()) if storm.any() else None,
                        float(hit_fixed[storm].mean()) if storm.any() else None])
        z90 = float(np.quantile(err_v / scale_v, .9))
        self.models["z90"] = z90
        group = np.digitize(disagree(Pe), np.quantile(disagree(Pv), [.25, .5, .75]))
        dis = [float(np.sqrt((err_e[group == i] ** 2).mean())) if (group == i).any() else 0.0 for i in range(4)]

        def damaged(missing=0.0, noise=0.0):
            r, Z = np.random.default_rng(5), X.copy()
            for q in range(1, T):                         # so a long gap cannot spread into test hours
                Z[q] = np.where(np.isnan(Z[q]), Z[q - 1], Z[q])
            Z = np.where(np.isnan(Z), self.models["mu"], Z)
            if noise:
                Z[:, :4] += r.normal(0, 1, (T, 4)) * self.models["sd"][:4] * noise
                Z[:, 0], Z[:, 1], Z[:, 3] = np.maximum(Z[:, 0], 200), np.maximum(Z[:, 1], .3), np.maximum(Z[:, 3], .3)
            for c in range(4 if missing else 0):
                i = 1
                while i < T:
                    if r.random() < missing / 6 / (1 - missing):
                        Z[i:i + 6, c] = Z[i - 1, c]       # last value carried forward
                        i += 6
                    else:
                        i += 1
            return Z
        mf, nf = [0, .1, .2, .3, .5], [0, .1, .25, .5, 1]
        miss, noise = {k: [] for k in Pe}, {k: [] for k in Pe}
        for levels, store, arg in ((mf, miss, "missing"), (nf, noise, "noise")):
            for level in levels:
                for k, p in self.predict_all(damaged(**{arg: level}), te).items():
                    store[k].append(dst_metrics(p, ye)["rmse"])

        self.say("Measuring input importance")
        imp = []
        for c in range(5):
            w = we.copy()
            w[:, :, c] = we[np.random.default_rng(c).permutation(len(te))][:, :, c]
            imp.append(dst_metrics(np.mean([n.predict(w) for n in self.models["cnn"]], 0), ye)["rmse"]
                       - models["CNN"]["rmse"])
        abl = [["Physics + CNN, average of 3", models["Hybrid"]["rmse"], models["Hybrid"]["storm"]]]
        for name, drop in (("Without IMF Bz in the network", 2), ("Without past Dst in the network", 4)):
            zero = lambda w: np.where(np.arange(5) == drop, 0, w)
            net = CNN1D(1, 10).fit(zero(wt), yt - pt, zero(wv), yv - pv)
            q = dst_metrics(pe + net.predict(zero(we)), ye)
            abl.append([name, q["rmse"], q["storm"]])
        abl += [["CNN only, no physics", models["CNN"]["rmse"], models["CNN"]["storm"]],
                ["Physics only, no learning", models["Physics"]["rmse"], models["Physics"]["storm"]]]

        # META: use the model with the lowest error over the last 48 already known hours.
        E = np.stack([(Pe[k] - ye) ** 2 for k in DST_MODELS], 1)
        chosen = np.full(len(te), 3)
        for i in range(48 + HORIZON, len(te)):
            chosen[i] = E[i - HORIZON - 48:i - HORIZON + 1].mean(0).argmin()
        meta = dst_metrics(np.stack([Pe[k] for k in DST_MODELS], 1)[np.arange(len(te)), chosen], ye)

        centre = int(np.argmin(ye))              # show ten days around the strongest test storm
        s = max(0, min(centre - 130, len(te) - 240))
        cut = slice(s, s + 240)
        r1 = lambda x: [round(float(q), 1) for q in x]
        hours = te[cut] + HORIZON
        dates = None
        if real:
            start = datetime(TRAIN_YEARS[0], 1, 1, tzinfo=timezone.utc)
            dates = [(start + timedelta(hours=int(h))).strftime("%d %b %Y") for h in hours]
        self.results = {
            "real": real, "years": list(TRAIN_YEARS), "models": models, "cal": cal, "dis": dis, "mf": mf, "miss": miss,
            "nf": nf, "noise": noise, "imp": imp, "abl": abl, "meta": meta, "z": z90, "cls": cls,
            "share": (np.bincount(chosen, minlength=4) / len(te)).tolist(),
            "psi": [stability_index(X[:a, c][~np.isnan(X[:a, c])], X[b:, c][~np.isnan(X[b:, c])]) for c in range(5)],
            "hist": [[round(q, 2) for q in h] for h in self.models["cnn"][0].history],
            "n": [len(tr), len(va), len(te)], "stormHours": int(storm.sum()), "created": datetime.now(timezone.utc).isoformat(),
            "w": {"dates": dates, "v": r1(X[hours, 0]), "n": r1(X[hours, 1]), "bz": r1(X[hours, 2]), "bt": r1(X[hours, 3]),
                  "obs": r1(ye[cut]), "pred": {k: r1(p[cut]) for k, p in Pe.items()},
                  "half": r1((z90 * scale_e)[cut]), "dis": r1(disagree(Pe)[cut]), "sel": chosen[cut].tolist()}}
        DATA_DIR.mkdir(exist_ok=True)
        m = self.models
        saved = {"results": self.results, "models": {"mu": m["mu"].tolist(), "sd": m["sd"].tolist(),
                 "ridge": m["ridge"].tolist(), "z90": z90, "cnn": self.pack(m["cnn"]), "hyb": self.pack(m["hyb"]),
                 "cls": self.pack(m["cls"])}}
        self.cache_file(real).write_text(json.dumps(clean(saved)), encoding="utf-8")
        self.say("Ready")

    def live_forecast(self, hourly):
        """Run the trained models on the last 24 measured hours from NOAA."""
        if not self.results or not hourly:
            return None
        by_time = {parse_time(h["time"]): h for h in hourly}
        with_dst = [t for t, h in by_time.items() if h.get("dst") is not None and h.get("v") is not None]
        if not with_dst:
            return None
        end = max(with_dst)
        rows = [by_time.get(end - timedelta(hours=WINDOW - 1 - i), {}) for i in range(WINDOW)]
        X = np.array([[np.nan if r.get(k) is None else r[k] for k in FEATURES] for r in rows], float)
        X = np.stack([fill_short_gaps(X[:, c]) for c in range(5)], 1)
        if np.isnan(X).any():
            return {"ready": False, "message": "Fewer than 24 complete hours have been collected so far."}
        idx = np.array([WINDOW - 1])
        P = {k: float(p[0]) for k, p in self.predict_all(X, idx).items()}
        half = self.models["z90"] * (3 + float(np.std([P[k] for k in DST_MODELS])))
        prob = self.models["cls"][0].predict(self.windows(X, idx))[0].tolist()
        return {"ready": True, "base": end.isoformat(), "target": (end + timedelta(hours=HORIZON)).isoformat(),
                "pred": P, "half": half, "prob": prob, "now": float(X[-1, 4])}


TRAINER = Trainer()
