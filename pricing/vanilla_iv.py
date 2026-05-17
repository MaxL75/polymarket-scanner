import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm


def black76_call_price(F, K, T, sigma, r=0.0):
    if T <= 0 or sigma <= 0:
        return max(F - K, 0.0)

    d1 = (np.log(F / K) + 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    return np.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d2))


def implied_vol_from_call_price(F, K, T, price, r=0.0):
    intrinsic = max(F - K, 0.0)

    if price <= intrinsic or T <= 0:
        return np.nan

    def objective(sigma):
        return black76_call_price(F, K, T, sigma, r) - price

    try:
        return brentq(objective, 0.0001, 5.0)
    except ValueError:
        return np.nan