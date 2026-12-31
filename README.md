# SignalProof — Tamper-Proof Trading Signals on Stellar

**Signal sellers fake their track records. SignalProof makes that impossible.**

Before a trade opens, the signal (symbol, side, entry, stop-loss, take-profit,
score, timestamp) is hashed with SHA-256 and the hash is anchored on Stellar.
The signal itself stays private while the trade runs. After the trade closes,
the full signal is revealed — and anyone can recompute the hash and check it
against the on-chain record. If even one digit was edited after the fact,
verification fails. The track record proves itself.

Built for **Stellar Hacks: Full Orbit** (DoraHacks). Runs on Stellar **testnet**
(friendbot-funded, no real funds).

## Run it (one command)

```bash
./run.sh          # creates venv, installs stellar-sdk, starts web demo
# open http://localhost:8080
```

The demo page lists anchored signals with live stats, a **Verify original**
button (hash recomputed server-side and compared with the hash memo fetched
live from Horizon — never against a locally stored copy), and a
**Tamper entry price & verify** button that quietly "improves" the entry by 1%
— verification immediately turns red. Every signal links to its Stellar
testnet transaction on stellar.expert.

CLI:

```bash
.venv/bin/python cli.py anchor --symbol BTC --side long --entry 47000 \
    --stop-loss 46788 --take-profit 47940 --score 85
.venv/bin/python cli.py close 0 --exit 47500 --pnl 0.52
.venv/bin/python cli.py verify 0     # fetches memo from Horizon; VALID / INVALID
.venv/bin/python cli.py list
.venv/bin/python test_signalproof.py # 5 tests, no pytest needed
```

## Proof it runs on Stellar (testnet)

Three real trades from a live AI trading agent were anchored during the
hackathon (symbol/side/prices/PnL only — no account data):

| Signal | Tx hash | Ledger |
|---|---|---|
| BTC short 46795.7 → 46267.8 (+0.450 USDT) | [`3c3fa682…28f01`](https://stellar.expert/explorer/testnet/tx/3c3fa68219937fd885ca0d66f140f17d3713dd9b54f4fd9af5f87a4ad4228f01) | 6411945 |
| SUI long 0.5680 → 0.5741 (+0.703 USDT) | [`3afb9c4a…edbe8`](https://stellar.expert/explorer/testnet/tx/3afb9c4a15cd74515a559048a08cadfed20aafc30a6b030e8bbee878897edbe8) | 6411946 |
| UNI long 4.381 → 4.410 (+0.429 USDT) | [`76679834…c002`](https://stellar.expert/explorer/testnet/tx/76679834f2cb3575c135155285613de1c0e859d129786e430ec4d1604b14c002) | 6411947 |

Each transaction carries the signal's SHA-256 in both a `manageData` entry
(`signalproof`) and a hash memo, so verification works via Horizon or any
explorer.

## How it works

```
 signal (private) ──SHA-256──▶ hash ──manageData + hash memo──▶ Stellar
        │                                                        │
   trade runs                                              immutable,
        │                                                  timestamped
   reveal signal + result ──recompute hash──▶ match? ✓ proven / ✗ tampered
```

- **Commit–reveal**: only the hash is public before close, so copy-trading
  front-runners learn nothing; the reveal is bound by the hash.
- **Canonical JSON** (sorted keys, fixed separators) makes hashing
  deterministic across implementations.
- **Cheap**: one classic Stellar transaction per signal (~0.00001 XLM fee,
  3–5 s finality) — no contract deployment needed, works today.
- **Stats you can trust**: win rate / PnL are computed only over signals
  whose anchors verify.

## Why Stellar

Anchoring needs a public, timestamped, append-only record that costs almost
nothing and settles in seconds — Stellar's classic operations (`manageData`,
hash memo) are exactly that, with Horizon as a free verification API. The
same design ports to mainnet unchanged; a Soroban registry contract and
x402 pay-per-signal unlocks are the natural next steps.

## Judging criteria

- **Working product (30)** — end-to-end live today: anchor → close → reveal →
  verify, web UI + CLI, real testnet txs above, one-command run.
- **Innovation (25)** — commit–reveal signal attestation is new on Stellar;
  turns "trust my screenshots" into cryptographic proof, and pairs naturally
  with AI trading agents that must prove their edge.
- **Market fit (25)** — signal groups, copy-trading platforms and AI-agent
  marketplaces all have the same fake-track-record problem; SignalProof is
  the verification layer they lack.
- **Code quality (20)** — small stdlib-only web app, typed core module,
  deterministic hashing, 7 passing tests, no secrets in repo (anchor key is
  generated locally and gitignored).

## Project layout

```
signalproof.py        core: hashing, anchoring, on-chain (Horizon) verification, stats
app.py                web demo (stdlib http.server, no framework)
cli.py                anchor / close / verify / list
seed_demo.py          anchors the 3 demo trades on testnet
test_signalproof.py   tests (tamper detection included)
data/signals.json     anchored signals + results (demo data)
run.sh                one-command demo
```

## Roadmap

- Soroban registry contract (multi-trader leaderboards, on-chain stats)
- x402 micropayments to unlock live signals before close
- Mainnet anchoring + verified-trader badges for copy-trading platforms

MIT License.
