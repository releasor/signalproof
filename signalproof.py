"""SignalProof core: hash-anchor trading signals on Stellar testnet.

A signal is committed BEFORE the trade by anchoring its SHA-256 hash in a
Stellar transaction (manageData + hash memo). After the trade closes, the
full signal is revealed; anyone can recompute the hash and check it against
the on-chain record, proving the signal existed before the outcome and was
never edited.
"""
import base64
import hashlib
import json
import os
import time

HORIZON = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"
NETWORK_PASSPHRASE = "Test SDF Network ; September 2015"
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "signals.json")
KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "anchor_key.txt")


def canonical(signal: dict) -> str:
    """Deterministic serialization: sorted keys, no whitespace variance."""
    return json.dumps(signal, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def signal_hash(signal: dict) -> str:
    return hashlib.sha256(canonical(signal).encode("utf-8")).hexdigest()


def load_signals() -> list:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return []


def save_signals(signals: list) -> None:
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(signals, f, indent=2, ensure_ascii=False)


def get_or_create_keypair():
    """Load the anchor account, or create + fund one via friendbot (testnet)."""
    from stellar_sdk import Keypair, Server
    import urllib.request

    if os.path.exists(KEY_FILE):
        with open(KEY_FILE) as f:
            return Keypair.from_secret(f.read().strip())
    kp = Keypair.random()
    req = urllib.request.Request(f"{FRIENDBOT}/?addr={kp.public_key}", headers={"User-Agent": "Mozilla/5.0"})
    urllib.request.urlopen(req, timeout=30).read()
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    with open(KEY_FILE, "w") as f:
        f.write(kp.secret)
    os.chmod(KEY_FILE, 0o600)
    return kp


def anchor_signal(signal: dict) -> dict:
    """Anchor a signal hash on Stellar testnet. Returns tx info."""
    from stellar_sdk import Server, TransactionBuilder, ManageData, HashMemo

    kp = get_or_create_keypair()
    server = Server(HORIZON)
    account = server.load_account(kp.public_key)
    h = signal_hash(signal)
    tx = (
        TransactionBuilder(account, NETWORK_PASSPHRASE, base_fee=1000)
        .append_operation(ManageData(data_name="signalproof", data_value=bytes.fromhex(h)[:64]))
        .add_memo(HashMemo(bytes.fromhex(h)))
        .set_timeout(60)
        .build()
    )
    tx.sign(kp)
    resp = server.submit_transaction(tx)
    return {
        "hash": h,
        "tx_hash": resp["hash"],
        "ledger": resp["ledger"],
        "account": kp.public_key,
        "anchored_at": int(time.time()),
        "explorer": f"https://stellar.expert/explorer/testnet/tx/{resp['hash']}",
    }


def verify_signal(signal: dict, expected_hash: str) -> bool:
    """True iff the revealed signal hashes to the anchored value."""
    return signal_hash(signal) == expected_hash


def fetch_onchain_record(tx_hash: str) -> dict | None:
    """Read the anchored hash back from Horizon (the chain, not local data).

    Returns {"hash": <hex>, "ledger": int, "created_at": str} or None if the
    transaction is absent, has no hash memo, or Horizon is unreachable.
    Horizon returns hash memos base64-encoded; we decode to hex so it can be
    compared directly with signal_hash().
    """
    import urllib.request

    try:
        req = urllib.request.Request(
            f"{HORIZON}/transactions/{tx_hash}",
            headers={"User-Agent": "SignalProof/1.1"},
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            tx = json.load(r)
        if tx.get("memo_type") == "hash" and tx.get("successful"):
            return {
                "hash": base64.b64decode(tx["memo"]).hex(),
                "ledger": tx.get("ledger"),
                "created_at": tx.get("created_at"),
            }
    except Exception:
        return None
    return None


def fetch_onchain_memo(tx_hash: str) -> str | None:
    """Hex of the on-chain hash memo, or None (see fetch_onchain_record)."""
    rec = fetch_onchain_record(tx_hash)
    return rec["hash"] if rec else None


def verify_onchain(signal: dict, tx_hash: str, fetcher=fetch_onchain_record) -> dict:
    """Verify a revealed signal against the hash actually stored on Stellar.

    Unlike verify_signal(), which compares against a locally stored hash,
    this fetches the memo from Horizon, so a tampered local record cannot
    fake a pass. `valid` is True only when the recomputed hash equals the
    on-chain memo; `onchain` is None when Horizon could not be reached, in
    which case `valid` is False and `error` explains why.
    """
    computed = signal_hash(signal)
    onchain = fetcher(tx_hash)
    if onchain is None:
        return {
            "valid": False,
            "computed_hash": computed,
            "onchain_hash": None,
            "tx_hash": tx_hash,
            "source": "horizon-testnet",
            "error": "could not read hash memo from Horizon",
        }
    return {
        "valid": computed == onchain["hash"],
        "computed_hash": computed,
        "onchain_hash": onchain["hash"],
        "ledger": onchain.get("ledger"),
        "anchored_at": onchain.get("created_at"),
        "tx_hash": tx_hash,
        "source": "horizon-testnet",
    }


def stats(signals: list) -> dict:
    closed = [s for s in signals if s.get("result")]
    wins = [s for s in closed if s["result"]["pnl_usdt"] > 0]
    total = sum(s["result"]["pnl_usdt"] for s in closed)
    return {
        "total_signals": len(signals),
        "closed": len(closed),
        "wins": len(wins),
        "win_rate": round(100 * len(wins) / len(closed), 1) if closed else 0,
        "total_pnl_usdt": round(total, 3),
        "avg_pnl_usdt": round(total / len(closed), 3) if closed else 0,
    }
