import requests
import pandas as pd


def fetch_polymarket_markets(search_term="", max_pages=10, page_size=500):
    url = "https://gamma-api.polymarket.com/markets"

    all_markets = []

    for page in range(max_pages):
        params = {
            "limit": page_size,
            "offset": page * page_size,
            "closed": "false",
            "active": "true",
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        markets = response.json()

        if not markets:
            break

        all_markets.extend(markets)

    df = pd.DataFrame(all_markets)

    if df.empty:
        return df

    if search_term:
        search_term = search_term.lower()

        searchable_cols = ["question", "description", "slug"]

        mask = False
        for col in searchable_cols:
            if col in df.columns:
                mask = mask | df[col].fillna("").str.lower().str.contains(search_term)

        df = df[mask]

    return df