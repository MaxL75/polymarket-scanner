import yfinance as yf
import pandas as pd


def get_spy_expiries():
    ticker = yf.Ticker("SPY")
    return ticker.options


def get_spy_option_chain(expiry):
    ticker = yf.Ticker("SPY")
    chain = ticker.option_chain(expiry)
    return chain.calls


def get_listed_iv_for_strikes(expiry, strikes):
    chain = get_spy_option_chain(expiry)

    if chain.empty:
        return {}

    chain = chain[["strike", "impliedVolatility"]].dropna()

    iv_map = {}

    for K in strikes:
        closest_idx = (chain["strike"] - K).abs().idxmin()
        closest_row = chain.loc[closest_idx]

        iv_map[K] = {
            "matched_strike": closest_row["strike"],
            "listed_iv": closest_row["impliedVolatility"],
        }

    return iv_map