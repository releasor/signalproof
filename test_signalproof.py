"""Run: python3 -m pytest test_signalproof.py  (or plain python3 test_signalproof.py)"""
from signalproof import load_signals, signal_hash, stats, verify_signal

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


def test_stats():
    s = stats(load_signals())
    assert s["closed"] >= 3 and 0 <= s["win_rate"] <= 100


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
    print("all tests passed")
