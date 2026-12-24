"""Anchor 3 real historical trades (symbol/side/price/pnl only) as demo data."""
from signalproof import anchor_signal, load_signals, save_signals

TRADES = [
    {"symbol":"BTC","side":"short","entry":46795.7,"stop_loss":47006.3,"take_profit":45859.8,"score":85,
     "timestamp":"2026-12-23T15:00:00+00:00","exit":46267.8,"pnl":0.450},
    {"symbol":"SUI","side":"long","entry":0.5680,"stop_loss":0.5654,"take_profit":0.5794,"score":70,
     "timestamp":"2026-12-23T17:53:00+00:00","exit":0.5741,"pnl":0.703},
    {"symbol":"UNI","side":"long","entry":4.381,"stop_loss":4.361,"take_profit":4.469,"score":85,
     "timestamp":"2026-12-24T01:42:00+00:00","exit":4.410,"pnl":0.429},
]
signals = load_signals()
for t in TRADES:
    sig = {k: t[k] for k in ("symbol","side","entry","stop_loss","take_profit","score","timestamp")}
    anchor = anchor_signal(sig)
    signals.append({"signal": sig, "anchor": anchor,
                    "result": {"exit_price": t["exit"], "pnl_usdt": t["pnl"]}})
    print(t["symbol"], anchor["tx_hash"], "ledger", anchor["ledger"])
save_signals(signals)
print("saved", len(signals))
