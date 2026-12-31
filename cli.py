"""SignalProof CLI.

  python3 cli.py anchor --symbol BTC --side long --entry 46795.7 \
      --stop-loss 46585 --take-profit 47731 --score 85
  python3 cli.py close 0 --exit 46267.8 --pnl 0.450
  python3 cli.py verify 0
  python3 cli.py list
"""
import argparse
import datetime
import json
import sys

from signalproof import anchor_signal, load_signals, save_signals, stats, verify_onchain


def main():
    p = argparse.ArgumentParser(prog="signalproof")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("anchor", help="hash + anchor a new signal on Stellar testnet")
    a.add_argument("--symbol", required=True)
    a.add_argument("--side", choices=["long", "short"], required=True)
    a.add_argument("--entry", type=float, required=True)
    a.add_argument("--stop-loss", type=float, required=True)
    a.add_argument("--take-profit", type=float, required=True)
    a.add_argument("--score", type=int, default=0)

    c = sub.add_parser("close", help="reveal result for an anchored signal")
    c.add_argument("index", type=int)
    c.add_argument("--exit", type=float, required=True)
    c.add_argument("--pnl", type=float, required=True)

    v = sub.add_parser("verify", help="recompute hash and compare with the on-chain memo fetched from Horizon")
    v.add_argument("index", type=int)

    sub.add_parser("list", help="list signals + stats")
    args = p.parse_args()
    signals = load_signals()

    if args.cmd == "anchor":
        signal = {
            "symbol": args.symbol, "side": args.side, "entry": args.entry,
            "stop_loss": args.stop_loss, "take_profit": args.take_profit,
            "score": args.score,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        anchor = anchor_signal(signal)
        signals.append({"signal": signal, "anchor": anchor, "result": None})
        save_signals(signals)
        print(json.dumps({"signal": signal, "anchor": anchor}, indent=2))
    elif args.cmd == "close":
        signals[args.index]["result"] = {"exit_price": args.exit, "pnl_usdt": args.pnl}
        save_signals(signals)
        print("closed:", json.dumps(signals[args.index], indent=2))
    elif args.cmd == "verify":
        rec = signals[args.index]
        result = verify_onchain(rec["signal"], rec["anchor"]["tx_hash"])
        print(json.dumps(result, indent=2))
        print("VALID" if result["valid"] else "INVALID")
        sys.exit(0 if result["valid"] else 1)
    elif args.cmd == "list":
        print(json.dumps({"signals": signals, "stats": stats(signals)}, indent=2))


if __name__ == "__main__":
    main()
