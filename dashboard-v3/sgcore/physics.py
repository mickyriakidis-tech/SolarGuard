"""Space weather physics: pressure, coupling, Kp, Dst and the Drag-Based Model."""
from sgcore.settings import *

SOLAR_RADIUS_KM = 695700.0
AU_KM = 149597870.7
DBM_START_KM = 20 * SOLAR_RADIUS_KM
DBM_GAMMA = 2e-7                 # drag parameter per km, from day31_dbm_foundation.py


def dynamic_pressure(n, v):
    """Solar wind dynamic pressure in nPa (n in /cm3, v in km/s)."""
    return 1.6726e-6 * n * v * v


def newell_raw(v, by, bz):
    """Newell coupling: v^(4/3) * B_T^(2/3) * sin^(8/3)(clock angle / 2)."""
    bt = math.hypot(by, bz)
    if bt == 0:
        return 0.0
    theta = math.atan2(abs(by), bz)
    return v ** (4 / 3) * bt ** (2 / 3) * math.sin(theta / 2) ** (8 / 3)


def newell_index(v, by, bz):
    return min(100.0, newell_raw(v, by, bz) / 350.0)


def estimate_kp(v, n, by, bz):
    """Kp estimate from solar wind (Newell et al. 2008 regression)."""
    return clamp(0.05 + 2.244e-4 * newell_raw(v, by, bz) + 2.844e-6 * math.sqrt(max(n, 0)) * v * v, 0, 9)


def obrien_step(dst_star, ey):
    """One hour of the O'Brien-McPherron (2000) ring current equation."""
    q = -4.4 * (ey - 0.49) if ey > 0.49 else 0.0
    return dst_star + q - dst_star / (2.4 * math.exp(9.74 / (4.69 + ey)))


def burton_step(dst_star, ey):
    """One hour of the Burton et al. (1975) ring current equation."""
    return dst_star + (-5.4 * (ey - 0.5) if ey > 0.5 else 0.0) - dst_star / 7.7


def dst_forecast(v, n, bz, dst0, hours=24):
    """Two physics forecasts of Dst. The southward field fades 7% per hour."""
    p = math.sqrt(dynamic_pressure(n, v))
    ey = v * max(-bz, 0) * 1e-3
    a, b = dst0 - 7.26 * p + 11, dst0 - 15.8 * p + 20
    first, second = [dst0], [dst0]
    for h in range(hours):
        e = ey * 0.93 ** h
        a, b = obrien_step(a, e), burton_step(b, e)
        first.append(a + 7.26 * p - 11)
        second.append(b + 15.8 * p - 20)
    return first, second


def dbm_state(t_seconds, v0, w, gamma=DBM_GAMMA, start=DBM_START_KM):
    """Drag-Based Model, exact solution of dv/dt = -gamma (v-w)|v-w|."""
    dv = v0 - w
    k = 1 + gamma * abs(dv) * t_seconds
    speed = w + dv / k
    distance = start + w * t_seconds + math.copysign(math.log(k) / gamma, dv)
    return speed, distance


def dbm_arrival(v0, w, gamma=DBM_GAMMA, start=DBM_START_KM):
    """Hours from the start distance (20 solar radii) to 1 AU, and the arrival speed."""
    low, high = 0.0, 400 * 3600.0
    for _ in range(60):
        mid = (low + high) / 2
        if dbm_state(mid, v0, w, gamma, start)[1] < AU_KM:
            low = mid
        else:
            high = mid
    return high / 3600, dbm_state(high, v0, w, gamma, start)[0]


def dbm_report(v0, w):
    hours, speed = dbm_arrival(v0, w)
    spread = sorted(dbm_arrival(v0, w, DBM_GAMMA * f)[0] for f in (0.5, 2.0))
    t = [i * hours / 40 for i in range(41)]
    return {"v0": v0, "w": w, "hours": hours, "speed": speed, "range": spread, "t": t,
            "v": [dbm_state(h * 3600, v0, w)[0] for h in t]}
