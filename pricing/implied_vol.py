import numpy as np
from scipy.stats import norm


def digital_prob_black76(F, K, T, sigma):
    if T <= 0 or sigma <= 0:
        return np.nan

    d2 = (np.log(F / K) - 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
    return norm.cdf(d2)


def implied_vol_from_digital_prob(F, K, T, target_prob):
    """
    Inverts P(F_T > K) = N(d2).

    Important:
    For some F, K, T, and probability combinations,
    no Black-76 implied vol exists.
    """

    if T <= 0 or target_prob <= 0 or target_prob >= 1:
        return np.nan

    z = norm.ppf(target_prob)

    # Equation:
    # z * sigma * sqrt(T) = ln(F/K) - 0.5 * sigma^2 * T
    #
    # Rearranged:
    # 0.5*T*sigma^2 + z*sqrt(T)*sigma - ln(F/K) = 0

    a = 0.5 * T
    b = z * np.sqrt(T)
    c = -np.log(F / K)

    discriminant = b**2 - 4 * a * c

    if discriminant < 0:
        return np.nan

    root1 = (-b + np.sqrt(discriminant)) / (2 * a)
    root2 = (-b - np.sqrt(discriminant)) / (2 * a)

    roots = [root for root in [root1, root2] if root > 0]

    if not roots:
        return np.nan

    # Use the lower positive root as default
    return min(roots)

import numpy as np
from scipy.optimize import brentq


def one_touch_prob_mc(F0, barrier, T, sigma, direction="up", n_paths=40_000, n_steps=500):
    if T <= 0 or sigma <= 0:
        if direction == "up":
            return float(F0 >= barrier)
        else:
            return float(F0 <= barrier)

    dt = T / n_steps
    logS = np.full(n_paths, np.log(F0))
    touched = np.zeros(n_paths, dtype=bool)

    for _ in range(n_steps):
        z = np.random.normal(size=n_paths)
        logS += -0.5 * sigma**2 * dt + sigma * np.sqrt(dt) * z
        S = np.exp(logS)

        if direction == "up":
            touched |= S >= barrier
        else:
            touched |= S <= barrier

    return touched.mean()


def implied_vol_from_one_touch_prob(F0, barrier, T, target_prob, direction="up"):
    if target_prob <= 0 or target_prob >= 1:
        return np.nan

    def objective(sigma):
        return one_touch_prob_mc(F0, barrier, T, sigma, direction=direction) - target_prob

    try:
        return brentq(objective, 0.01, 5.0)
    except ValueError:
        return np.nan