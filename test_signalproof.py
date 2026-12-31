"""Run: python3 -m pytest test_signalproof.py  (or plain python3 test_signalproof.py)"""
from signalproof import load_signals, signal_hash, stats, verify_onchain, verify_signal

SIG = {"symbol": "BTC", "side": "short", "entry": 46795.7, "stop_loss": 47006.3,
       "take_profit": 45859.8, "score": 85, "timestamp": "2026-12-23T15:00:00+00:00"}


def test_hash_deterministic():
    assert signal_hash(SIG) == signal_hash(dict(reversed(list(SIG.items()))))


def test_verify_original_passes():
    assert verify_signal(SIG, signal_hash(SIG))


def test_verify_tampered_fails():
    tampered = dict(SIG, entry=46795.8)  # one digit changed
    assert not verify_signal(tampered, signal_hash(SIG))


def test_demo_data_anchored_and_valid():
    signals = load_signals()
    assert len(signals) >= 3
    for rec in signals:
        assert len(rec["anchor"]["tx_hash"]) == 64
        assert verify_signal(rec["signal"], rec["anchor"]["hash"])


def test_verify_onchain_uses_chain_memo_not_local():
    # Fetcher stands in for Horizon: it returns the memo stored on-chain.
    onchain = {"hash": signal_hash(SIG), "ledger": 6411945,
               "created_at": "2026-12-24T03:36:24Z"}
    ok = verify_onchain(SIG, "ab" * 32, fetcher=lambda tx: onchain)
    assert ok["valid"] and ok["onchain_hash"] == signal_hash(SIG)
    assert ok["ledger"] == 6411945 and ok["source"] == "horizon-testnet"
    tampered = dict(SIG, entry=SIG["entry"] * 1.01)
    bad = verify_onchain(tampered, "ab" * 32, fetcher=lambda tx: onchain)
    assert not bad["valid"] and bad["computed_hash"] != bad["onchain_hash"]


def test_verify_onchain_unreachable_horizon_fails_closed():
    r = verify_onchain(SIG, "ab" * 32, fetcher=lambda tx: None)
    assert not r["valid"] and r["onchain_hash"] is None and r["error"]


def test_stats():
    s = stats(load_signals())
    assert s["closed"] >= 3 and 0 <= s["win_rate"] <= 100


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
    print("all tests passed")
