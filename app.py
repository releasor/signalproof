"""SignalProof web demo — stdlib only, one command: python3 app.py

Shows anchored signals, one-click verification (recompute hash vs on-chain
record), a tamper demo, and track-record stats.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

from signalproof import load_signals, stats, verify_onchain

PORT = int(os.environ.get("PORT", "8080"))

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>SignalProof — tamper-proof trading signals on Stellar</title>
<style>
body{font-family:system-ui,sans-serif;max-width:960px;margin:40px auto;padding:0 20px;background:#0b1020;color:#e8ecf8}
h1{font-size:32px} .sub{color:#9aa7c7}
.card{background:#141b33;border:1px solid #26305a;border-radius:12px;padding:16px 20px;margin:14px 0}
.win{color:#4ade80}.loss{color:#f87171}.mono{font-family:ui-monospace,monospace;font-size:12px;word-break:break-all}
button{background:#5b8cff;color:#fff;border:0;border-radius:8px;padding:8px 16px;cursor:pointer}
button.tamper{background:#374151} .ok{color:#4ade80;font-weight:700}.bad{color:#f87171;font-weight:700}
a{color:#8ab4ff} .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.stat{background:#141b33;border:1px solid #26305a;border-radius:12px;padding:14px;text-align:center}
.stat b{font-size:26px;display:block}
</style></head><body>
<h1>🛡️ SignalProof</h1>
<p class="sub">Trading signals hashed and anchored on Stellar <b>before</b> the trade.
After close, the full signal is revealed — anyone can verify it was never edited.
No more fake track records.</p>
<div class="grid" id="stats"></div>
<h2>Anchored signals</h2><div id="list">Loading…</div>
<script>
async function load(){
  const d = await (await fetch('/api/signals')).json();
  const s = d.stats;
  document.getElementById('stats').innerHTML =
    [['Signals anchored',s.total_signals],['Closed',s.closed],['Win rate',s.win_rate+'%'],
     ['Total PnL (USDT)',s.total_pnl_usdt],['Avg PnL',s.avg_pnl_usdt]]
     .map(x=>`<div class="stat"><b>${x[1]}</b>${x[0]}</div>`).join('');
  document.getElementById('list').innerHTML = d.signals.map((r,i)=>{
    const g=r.signal, res=r.result;
    const pnl = res ? `<span class="${res.pnl_usdt>=0?'win':'loss'}">${res.pnl_usdt>=0?'+':''}${res.pnl_usdt} USDT</span> (exit ${res.exit_price})` : 'open';
    return `<div class="card">
      <b>${g.symbol} ${g.side.toUpperCase()}</b> · entry ${g.entry} · SL ${g.stop_loss} · TP ${g.take_profit}
      · score ${g.score} · ${g.timestamp}<br>
      Result: ${pnl}<br>
      <span class="mono">sha256: ${r.anchor.hash}</span><br>
      <span class="mono">tx: <a href="${r.anchor.explorer}" target="_blank">${r.anchor.tx_hash}</a> (ledger ${r.anchor.ledger})</span><br><br>
      <button onclick="verify(${i},false)">Verify original</button>
      <button class="tamper" onclick="verify(${i},true)">Tamper entry price &amp; verify</button>
      <span id="v${i}"></span></div>`;
  }).join('');
}
async function verify(i,tamper){
  const r = await (await fetch(`/api/verify?i=${i}&tamper=${tamper?1:0}`)).json();
  document.getElementById('v'+i).innerHTML = r.valid
    ? ' <span class="ok">✓ VALID — matches hash memo read live from Horizon (ledger '+r.ledger+')</span>'
    : r.error ? ' <span class="bad">⚠ Could not reach Horizon — try again</span>' : ' <span class="bad">✗ INVALID — does not match on-chain memo, tampering detected</span>';
}
load();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        signals = load_signals()
        if u.path == "/":
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif u.path == "/api/signals":
            self._json({"signals": signals, "stats": stats(signals)})
        elif u.path == "/api/verify":
            q = parse_qs(u.query)
            i = int(q.get("i", ["0"])[0])
            tamper = q.get("tamper", ["0"])[0] == "1"
            rec = signals[i]
            sig = dict(rec["signal"])
            if tamper:
                sig["entry"] = sig["entry"] * 1.01  # quietly "improve" the entry
            # Verify against the memo fetched live from Horizon, not the
            # locally stored hash, so the demo cannot fake a pass.
            result = verify_onchain(sig, rec["anchor"]["tx_hash"])
            result["anchored_hash"] = result["onchain_hash"]
            self._json(result)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"SignalProof demo at http://localhost:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
