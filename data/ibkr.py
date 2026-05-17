import asyncio
import pandas as pd


def ensure_event_loop():
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)


def connect_ibkr(host="127.0.0.1", port=7497, client_id=1):
    ensure_event_loop()

    from ib_insync import IB

    ib = IB()
    ib.connect(host, port, clientId=client_id)
    return ib


def get_cl_future_price(ib, expiry="202606"):
    ensure_event_loop()

    from ib_insync import Future

    contract = Future(
        symbol="CL",
        lastTradeDateOrContractMonth=expiry,
        exchange="NYMEX",
        currency="USD",
    )

    ib.qualifyContracts(contract)

    ticker = ib.reqMktData(contract, "", False, False)
    ib.sleep(2)

    return ticker.marketPrice()


def get_cl_call_option_price(ib, option_expiry, strike):
    ensure_event_loop()

    from ib_insync import FuturesOption

    option = FuturesOption(
        symbol="CL",
        lastTradeDateOrContractMonth=option_expiry,
        strike=strike,
        right="C",
        exchange="NYMEX",
        currency="USD",
    )

    ib.qualifyContracts(option)

    ticker = ib.reqMktData(option, "", False, False)
    ib.sleep(2)

    bid = ticker.bid
    ask = ticker.ask
    last = ticker.last

    if bid is not None and ask is not None and bid > 0 and ask > 0:
        mid = (bid + ask) / 2
    else:
        mid = last

    return {
        "strike": strike,
        "bid": bid,
        "ask": ask,
        "last": last,
        "mid": mid,
    }