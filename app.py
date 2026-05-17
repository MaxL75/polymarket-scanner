import streamlit as st
import pandas as pd

from data.polymarket import fetch_polymarket_markets
from data.yahoo import get_spy_expiries, get_spy_option_chain, get_listed_iv_for_strikes
from pricing.implied_vol import implied_vol_from_digital_prob
from pricing.implied_vol import implied_vol_from_one_touch_prob

st.set_page_config(page_title="Polymarket Vol Scanner", layout="wide")

st.title("Polymarket Vol Scanner")

st.write(
    "Compare Polymarket binary probabilities with option-implied volatility."
)

# --------------------------------------------------
# SECTION 1 — POLYMARKET SEARCH
# --------------------------------------------------

st.divider()
st.header("1. Search Polymarket Markets")

query = st.text_input("Search Polymarket markets", value="SPY")

if st.button("Search Polymarket"):
    try:
        with st.spinner("Searching Polymarket..."):
            df_poly = fetch_polymarket_markets(query)

        st.write(f"Found {len(df_poly)} matching markets")

        if df_poly.empty:
            st.warning("No markets found. Try: SPY, S&P, stock market, Nasdaq, Bitcoin.")
        else:
            useful_cols = [
                "id",
                "question",
                "volume",
                "liquidity",
                "endDate",
                "active",
                "closed",
            ]

            existing_cols = [col for col in useful_cols if col in df_poly.columns]

            st.dataframe(
                df_poly[existing_cols],
                use_container_width=True,
            )

    except Exception as e:
        st.error(f"Polymarket search failed: {e}")


# --------------------------------------------------
# SECTION 2 — SPY OPTION CHAIN FROM YAHOO
# --------------------------------------------------

st.divider()
st.header("2. SPY Option Chain")

try:
    expiries = get_spy_expiries()

    if len(expiries) == 0:
        st.warning("No SPY option expiries found from Yahoo.")
    else:
        selected_expiry = st.selectbox(
            "Select SPY option expiry",
            expiries,
        )

        if st.button("Load SPY option chain"):
            with st.spinner("Loading SPY option chain..."):
                chain = get_spy_option_chain(selected_expiry)

            cols = [
                "strike",
                "bid",
                "ask",
                "lastPrice",
                "impliedVolatility",
                "volume",
                "openInterest",
            ]

            existing_cols = [col for col in cols if col in chain.columns]

            st.dataframe(
                chain[existing_cols],
                use_container_width=True,
            )

except Exception as e:
    st.error(f"Could not load SPY option data: {e}")


# --------------------------------------------------
# SECTION 3 — SEMI-AUTOMATIC VOL SCANNER
# --------------------------------------------------

st.divider()
st.header("3. Polymarket vs SPY Vol Scanner")

st.write(
    "Enter Polymarket strike probabilities manually. "
    "The app automatically pulls the matching SPY listed implied volatility from Yahoo."
)

expiries = get_spy_expiries()

selected_scanner_expiry = st.selectbox(
    "Yahoo SPY option expiry for comparison",
    expiries,
    key="scanner_expiry",
)

col_a, col_b = st.columns(2)

with col_a:
    F = st.number_input("SPY forward / spot proxy", value=600.0)

with col_b:
    days_to_expiry = st.number_input("Days to expiry", value=30)

T = days_to_expiry / 365

col1, col2 = st.columns(2)

with col1:
    strikes_text = st.text_area(
        "Polymarket strikes",
        value="590\n600\n610",
    )

with col2:
    probs_text = st.text_area(
        "Polymarket YES probabilities",
        value="0.55\n0.50\n0.45",
    )

if st.button("Build Vol Scanner Table"):
    try:
        strikes = [float(x.strip()) for x in strikes_text.splitlines() if x.strip()]
        probs = [float(x.strip()) for x in probs_text.splitlines() if x.strip()]

        if len(strikes) != len(probs):
            st.error("You must enter the same number of strikes and probabilities.")
        else:
            iv_map = get_listed_iv_for_strikes(selected_scanner_expiry, strikes)

            rows = []

            for K, p in zip(strikes, probs):
                poly_iv = implied_vol_from_digital_prob(F, K, T, p)

                matched_strike = iv_map[K]["matched_strike"]
                listed_iv = iv_map[K]["listed_iv"]

                diff = poly_iv - listed_iv if pd.notna(poly_iv) else None

                rows.append(
                    {
                        "Polymarket Strike": K,
                        "Matched SPY Strike": matched_strike,
                        "Polymarket Prob": p,
                        "Poly Implied Vol": poly_iv,
                        "Yahoo Listed IV": listed_iv,
                        "Difference": diff,
                    }
                )

            df = pd.DataFrame(rows)

            display_df = df.copy()

            display_df["Polymarket Prob"] = display_df["Polymarket Prob"].map(
                lambda x: f"{x:.1%}"
            )

            display_df["Poly Implied Vol"] = display_df["Poly Implied Vol"].map(
                lambda x: "N/A" if pd.isna(x) else f"{x:.1%}"
            )

            display_df["Yahoo Listed IV"] = display_df["Yahoo Listed IV"].map(
                lambda x: f"{x:.1%}"
            )

            display_df["Difference"] = display_df["Difference"].map(
                lambda x: "N/A" if pd.isna(x) else f"{x:+.1%}"
            )

            st.dataframe(display_df, use_container_width=True)

            st.info(
                "Yahoo IV is matched to the closest available SPY option strike. "
                "This captures skew better than using one flat IV."
            )

    except Exception as e:
        st.error(f"Could not build scanner table: {e}")

st.divider()
st.header("4. One-Touch Barrier Scanner")

st.write(
    "Use this for markets like: SPX hits 8000 before a given date. "
    "This is not a European digital; it is a one-touch barrier-style binary."
)

col_a, col_b, col_c = st.columns(3)

with col_a:
    F0_touch = st.number_input("Current SPX / SPY proxy level", value=6000.0)

with col_b:
    days_touch = st.number_input("Days to barrier market expiry", value=220)

with col_c:
    selected_touch_expiry = st.selectbox(
        "Yahoo SPY expiry for IV comparison",
        get_spy_expiries(),
        key="touch_expiry",
    )

T_touch = days_touch / 365

col1, col2, col3 = st.columns(3)

with col1:
    barriers_text = st.text_area(
        "Barriers",
        value="6900\n7100\n7600\n7700\n7850\n8000",
    )

with col2:
    probs_touch_text = st.text_area(
        "Polymarket touch probabilities",
        value="0.39\n0.71\n0.45\n0.30\n0.25\n0.10",
    )

with col3:
    direction = st.selectbox(
        "Barrier direction",
        ["up", "down"],
    )

if st.button("Build One-Touch Scanner"):
    try:
        barriers = [float(x.strip()) for x in barriers_text.splitlines() if x.strip()]
        probs = [float(x.strip()) for x in probs_touch_text.splitlines() if x.strip()]

        if len(barriers) != len(probs):
            st.error("You must enter the same number of barriers and probabilities.")
        else:
            # For SPX-to-SPY proxy, divide barriers by roughly 10 if comparing to SPY.
            spy_equivalent_strikes = [b / 10 for b in barriers]

            iv_map = get_listed_iv_for_strikes(
                selected_touch_expiry,
                spy_equivalent_strikes,
            )

            rows = []

            for barrier, p, spy_k in zip(barriers, probs, spy_equivalent_strikes):
                touch_iv = implied_vol_from_one_touch_prob(
                    F0_touch,
                    barrier,
                    T_touch,
                    p,
                    direction=direction,
                )

                matched_strike = iv_map[spy_k]["matched_strike"]
                listed_iv = iv_map[spy_k]["listed_iv"]

                diff = touch_iv - listed_iv if pd.notna(touch_iv) else None

                rows.append(
                    {
                        "Barrier": barrier,
                        "SPY Equivalent Strike": spy_k,
                        "Matched SPY Strike": matched_strike,
                        "Polymarket Touch Prob": p,
                        "One-Touch Implied Vol": touch_iv,
                        "Yahoo Vanilla IV": listed_iv,
                        "Difference": diff,
                    }
                )

            df = pd.DataFrame(rows)

            display_df = df.copy()

            display_df["Polymarket Touch Prob"] = display_df[
                "Polymarket Touch Prob"
            ].map(lambda x: f"{x:.1%}")

            display_df["One-Touch Implied Vol"] = display_df[
                "One-Touch Implied Vol"
            ].map(lambda x: "N/A" if pd.isna(x) else f"{x:.1%}")

            display_df["Yahoo Vanilla IV"] = display_df[
                "Yahoo Vanilla IV"
            ].map(lambda x: f"{x:.1%}")

            display_df["Difference"] = display_df["Difference"].map(
                lambda x: "N/A" if pd.isna(x) else f"{x:+.1%}"
            )

            st.dataframe(display_df, use_container_width=True)

            st.warning(
                "Important: one-touch implied vol is not directly identical to vanilla option IV. "
                "It is still useful as a rough comparison, but barrier probabilities are more path-dependent."
            )

    except Exception as e:
        st.error(f"Could not build one-touch scanner: {e}")