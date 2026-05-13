import streamlit as st

from pricing.models import european_binary_prob, one_touch_prob_mc
from data.polymarket import fetch_polymarket_markets

st.set_page_config(page_title="Polymarket Scanner", layout="wide")

st.title("Polymarket Mispricing Scanner")

st.divider()
st.header("Polymarket search")

query = st.text_input("Search Polymarket markets", value="bitcoin")

if st.button("Search"):
    try:
        with st.spinner("Searching Polymarket..."):
            df = fetch_polymarket_markets(query)

        st.write(f"Found {len(df)} matching markets")

        if df.empty:
            st.warning(
                "No markets found. Try broader keywords like crypto, bitcoin, ethereum, trump, fed."
            )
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

            existing_cols = [col for col in useful_cols if col in df.columns]

            st.dataframe(
                df[existing_cols],
                use_container_width=True,
            )

    except Exception as e:
        st.error(f"Search failed: {e}")