from agent.strategy import signal

P = {"min_rvol": 2.0, "breakout_buffer_pct": 0.001, "min_move_pct": 0.02, "bias_boost": 0.2,
     "min_or_range_pct": 0.0075}


def feats(or_low, or_high, open_, last):
    return {"or_high": or_high, "or_low": or_low, "vwap": (or_low + or_high) / 2, "last": last, "open": open_,
            "move_pct": (last - open_) / open_, "rvol": 8.0}


def test_pinned_deal_stock_is_skipped_even_with_bias():
    side, _, why = signal(feats(70.82, 71.18, 71.095, 71.425), P, "long")
    assert side is None and "opening range" in why


def test_normal_range_still_breaks_out():
    assert signal(feats(16.45, 18.285, 17.065, 18.32), P)[0] == "buy"


def test_range_filter_is_off_when_unset():
    off = {k: v for k, v in P.items() if k != "min_or_range_pct"}
    assert signal(feats(70.82, 71.18, 71.095, 71.425), off, "long")[0] == "buy"


def test_stretched_from_vwap_is_skipped():
    f = feats(4.82, 5.45, 4.825, 6.03)
    f["vwap"] = 5.48
    side, _, why = signal(f, P)
    assert side is None and "VWAP" in why


def test_modest_extension_still_trades():
    f = feats(4.82, 5.45, 4.825, 5.6)
    f["vwap"] = 5.3
    assert signal(f, P)[0] == "buy"


def test_huge_move_without_catalyst_is_skipped():
    f = feats(5.22, 6.505, 5.22, 7.65)
    f["vwap"] = 7.4962
    side, _, why = signal(f, P)
    assert side is None and "too large" in why


def test_huge_move_with_catalyst_still_trades():
    f = feats(5.22, 6.505, 5.22, 7.65)
    f["vwap"] = 7.4962
    assert signal(f, P, "long")[0] == "buy"
