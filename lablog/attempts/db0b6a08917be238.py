import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "failed_morning_high_fade_short"
    hypothesis = ("Stock short: a session whose high was set before 11:00 ET and is at least 1% above the open has "
                  "spent its morning buying; after 12:00 ET, when no new high has printed and a red bar closes below "
                  "VWAP, late buyers are trapped and the drift lower should cover 0.10% round-trip costs.")
    source = "trading folklore (failed morning high); docs/strategy-ideas.md short-side idea, distinct from thin_high_fade and upside_climax"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        g = df.groupby("session")
        o = g["o"].transform("first")
        morning_high = df["h"].where(hm < 660).groupby(df["session"]).transform("max")
        sess_high = g["h"].cummax()
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(df["session"]).cumsum() / df["v"].groupby(df["session"]).cumsum()
        return ((hm >= 720) & (hm <= 900)
                & (morning_high / o - 1 > 0.01)
                & (sess_high <= morning_high)
                & (df["c"] < vwap)
                & (df["c"] < df["o"]))
