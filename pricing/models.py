import numpy as np
from scipy.stats import norm


def european_binary_prob(F, K, T, sigma):
    if T <= 0 or sigma <= 0:
        return float(F > K)

    d2 = (np.log(F / K) - 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
    return norm.cdf(d2)


def one_touch_prob_mc(F0, barrier, T, sigma, n_paths=50_000, n_steps=300):
    if T <= 0 or sigma <= 0:
        return float(F0 >= barrier)

    dt = T / n_steps
    logF = np.full(n_paths, np.log(F0))
    touched = np.zeros(n_paths, dtype=bool)

    for _ in range(n_steps):
        z = np.random.normal(size=n_paths)
        logF += -0.5 * sigma**2 * dt + sigma * np.sqrt(dt)
        F = np.exp(logF)
        touched |= F >= barrier

    return touched.mean()