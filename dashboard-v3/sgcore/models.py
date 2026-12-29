"""The 1D-CNN, the physics forecast and the metrics, in plain numpy."""
from sgcore.settings import *
from sgcore.physics import *

WINDOW, HORIZON = 24, 3          # 24 hours in, 3 hours ahead
CLASSES = ("QUIET", "MODERATE", "ELEVATED")
FEATURES = ("v", "n", "bz", "bt", "dst")


class CNN1D:
    """Conv(5 hours, 12 filters) - ReLU - average pool - dense(24) - ReLU - output."""

    def __init__(self, outputs=1, seed=0, filters=12, kernel=5, dense=24):
        r = np.random.default_rng(seed)
        self.outputs, self.kernel, self.rng = outputs, kernel, r
        pooled = (WINDOW - kernel + 1) // 2
        self.params = [r.normal(0, .17, (kernel * len(FEATURES), filters)), np.zeros(filters),
                       r.normal(0, 1, (pooled * filters, dense)) / math.sqrt(pooled * filters), np.zeros(dense),
                       r.normal(0, .2, (dense, outputs)), np.zeros(outputs)]
        self.mean, self.std, self.history = 0.0, 1.0, []

    def forward(self, X):
        W, b, W2, b2, W3, b3 = self.params
        U = np.stack([X[:, i:i + self.kernel].reshape(len(X), -1) for i in range(WINDOW - self.kernel + 1)], 1)
        z = U @ W + b
        h = np.maximum(z, 0)
        P = h.shape[1] // 2
        flat = ((h[:, 0:2 * P:2] + h[:, 1:2 * P:2]) / 2).reshape(len(X), -1)
        z2 = flat @ W2 + b2
        g = np.maximum(z2, 0)
        return g @ W3 + b3, (U, z, P, flat, z2, g)

    def loss_and_slope(self, out, Y, weights):
        if self.outputs == 1:
            e = out[:, 0] - Y
            return float(np.mean(e ** 2)), 2 * e[:, None] / len(Y)
        p = softmax(out)
        w = weights[Y]
        slope = p.copy()
        slope[np.arange(len(Y)), Y] -= 1
        return float(-(w * np.log(p[np.arange(len(Y)), Y] + 1e-12)).mean()), slope * w[:, None] / len(Y)

    def fit(self, X, Y, Xv, Yv, epochs=24, batch=64, lr=2e-3, weights=None):
        if self.outputs == 1:
            self.mean, self.std = float(Y.mean()), float(Y.std())
            Y, Yv = (Y - self.mean) / self.std, (Yv - self.mean) / self.std
        m = [np.zeros_like(p) for p in self.params]
        s = [np.zeros_like(p) for p in self.params]
        best, keep, k = math.inf, self.params, 0
        for epoch in range(epochs):
            order, rate = self.rng.permutation(len(X)), lr * .93 ** epoch
            for j in range(0, len(X), batch):
                i = order[j:j + batch]
                out, (U, z, P, flat, z2, g) = self.forward(X[i])
                _, d = self.loss_and_slope(out, Y[i], weights)
                G = [None] * 6
                G[4], G[5] = g.T @ d, d.sum(0)
                dg = d @ self.params[4].T * (z2 > 0)
                G[2], G[3] = flat.T @ dg, dg.sum(0)
                df = (dg @ self.params[2].T).reshape(len(i), P, -1) / 2
                dz = np.zeros_like(z)
                dz[:, 0:2 * P:2], dz[:, 1:2 * P:2] = df, df
                dz *= z > 0
                G[0] = U.reshape(-1, U.shape[2]).T @ dz.reshape(-1, dz.shape[2])
                G[1] = dz.sum((0, 1))
                k += 1
                for q in range(6):
                    grad = G[q] + (2e-4 * self.params[q] if q in (0, 2) else 0)
                    m[q] = .9 * m[q] + .1 * grad
                    s[q] = .999 * s[q] + .001 * grad ** 2
                    self.params[q] = self.params[q] - rate * (m[q] / (1 - .9 ** k)) / (
                        np.sqrt(s[q] / (1 - .999 ** k)) + 1e-8)
            now = [self.loss_and_slope(self.forward(A)[0], B, weights)[0] for A, B in ((X[:4000], Y[:4000]), (Xv, Yv))]
            self.history.append([math.sqrt(x) * self.std for x in now] if self.outputs == 1 else now)
            if now[1] < best:
                best, keep = now[1], [p.copy() for p in self.params]
        self.params = keep
        return self

    def predict(self, X):
        out = self.forward(X)[0]
        return out[:, 0] * self.std + self.mean if self.outputs == 1 else softmax(out)


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def physics_ahead(X, idx):
    """O'Brien-McPherron forecast HORIZON hours ahead from the last known hour."""
    v, n, bz, _, dst = X[idx].T
    p = np.sqrt(dynamic_pressure(np.maximum(n, .1), v))
    ds, ey = dst - 7.26 * p + 11, v * np.maximum(-bz, 0) * 1e-3
    for h in range(HORIZON):
        e = ey * .93 ** h
        ds = ds + np.where(e > .49, -4.4 * (e - .49), 0) - ds / (2.4 * np.exp(9.74 / (4.69 + e)))
    return ds + 7.26 * p - 11


def dst_metrics(pred, obs):
    e, P, O = pred - obs, pred <= -50, obs <= -50
    hit = int((P & O).sum())
    pr, rc = hit / max(int(P.sum()), 1), hit / max(int(O.sum()), 1)
    return {"mae": float(np.abs(e).mean()), "rmse": float(np.sqrt((e ** 2).mean())),
            "storm": float(np.sqrt((e[O] ** 2).mean())) if O.any() else None,
            "p": pr, "r": rc, "f1": 2 * pr * rc / max(pr + rc, 1e-9)}


def class_metrics(pred, obs):
    cm = np.zeros((3, 3), int)
    np.add.at(cm, (obs, pred), 1)
    recall = [float(cm[i, i] / max(cm[i].sum(), 1)) for i in range(3)]
    f1 = [float(2 * cm[i, i] / max(cm[i].sum() + cm[:, i].sum(), 1)) for i in range(3)]
    return {"acc": float(np.trace(cm) / cm.sum()), "f1": float(np.mean(f1)), "recall": recall, "cm": cm.tolist()}


def stability_index(a, b):
    """Population stability index between training and test inputs."""
    q = np.quantile(a, np.linspace(0, 1, 11))
    q[0], q[-1] = -1e9, 1e9
    A = np.histogram(a, q)[0] / len(a) + 1e-4
    B = np.histogram(b, q)[0] / len(b) + 1e-4
    return float(((B - A) * np.log(B / A)).sum())
