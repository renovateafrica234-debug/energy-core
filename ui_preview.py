import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from models.telemetry import CanonicalTelemetry
from services.savings_engine import NigeriaSavingsEngine, SiteEnergyConfig
from main import build_dashboard_snapshot


def sample_payload() -> dict:
    reading = CanonicalTelemetry(
        site_id="abuja-wuse2-01",
        vendor="solarman",
        device_sn="SLM-2026-8841",
        pv_power_w=3420.0,
        load_power_w=1850.0,
        grid_power_w=1200.0,
        grid_voltage_v=226.0,
        grid_present=True,
        battery_power_w=-1100.0,
        battery_soc_pct=42.0,
        battery_voltage_v=52.1,
        battery_temp_c=29.5,
    )
    engine = NigeriaSavingsEngine(
        SiteEnergyConfig(
            tariff_band="A",
            base_tariff_ngn_per_kwh=209.50,
            gen_rated_kva=10.0,
            fuel_type="petrol",
            fuel_price_ngn=1050.0,
        )
    )
    return build_dashboard_snapshot(
        reading,
        engine,
        remaining_meter_kwh=6.5,
        avg_hourly_grid_kw=1.2,
        gen_running=True,
        current_gen_kw=1.8,
    )


HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Kilo — Watt and Unit Wise</title>
  <style>
    :root {
      --bg: #FAF9F6;
      --surface: #FFFFFF;
      --ink: #0D221F;
      --muted: #5A6B67;
      --teal: #004D40;
      --teal-soft: #EBF3F1;
      --lemon: #D4E157;
      --line: #E5E8E6;
    }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--ink); padding: 16px; }
    .wrap { max-width: 520px; margin: 0 auto; display: flex; flex-direction: column; gap: 14px; }
    .topbar { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 2px 2px 4px; border-bottom: 1px solid var(--line); }
    .wordmark-wrap { display: flex; align-items: baseline; gap: 9px; flex-wrap: wrap; padding-bottom: 8px; }
    .wordmark { position: relative; display: inline-flex; align-items: center; font-size: 23px; font-weight: 800; letter-spacing: -0.045em; line-height: 1; color: var(--ink); }
    .wordmark::after { content: ""; display: inline-block; width: 7px; height: 7px; border-radius: 999px; background: var(--teal); margin-left: 2px; transform: translateY(-2px); box-shadow: 0 0 0 2px var(--lemon); }
    .wordmark-sub { font-size: 11px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); border-left: 1.5px solid var(--lemon); padding-left: 8px; }
    .sync-pill { font-size: 11px; color: var(--muted); white-space: nowrap; padding-bottom: 8px; }
    .card { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 16px; }
    .card-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 12px; }
    .card-title { font-size: 15px; font-weight: 700; letter-spacing: -0.015em; margin: 0; }
    .card-meta { font-size: 12px; color: var(--muted); }
    .flow-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1px; background: var(--line); border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
    .node { background: var(--surface); padding: 12px; }
    .node.accent { background: var(--teal-soft); }
    .node-label { font-size: 11px; font-weight: 600; letter-spacing: 0.03em; color: var(--muted); }
    .node-val { font-size: 19px; font-weight: 700; letter-spacing: -0.02em; margin-top: 4px; font-variant-numeric: tabular-nums; }
    .node-sub { font-size: 12px; color: var(--muted); margin-top: 3px; font-variant-numeric: tabular-nums; }
    .seg { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; background: #EFECE6; padding: 4px; border-radius: 12px; border: 1px solid #E2DDD4; }
    .seg-btn { border: 0; border-radius: 9px; padding: 9px 10px; font-size: 13px; font-weight: 600; cursor: pointer; background: transparent; color: var(--muted); transition: all 0.15s ease; }
    .seg-btn.active { background: var(--teal); color: #FFFFFF; box-shadow: 0 1px 2px rgba(0,0,0,0.08); }
    .rate-tag { display: inline-flex; align-items: center; gap: 6px; background: var(--lemon); color: var(--ink); font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 6px; margin-bottom: 10px; font-variant-numeric: tabular-nums; }
    .headline { font-size: 16px; font-weight: 700; letter-spacing: -0.015em; line-height: 1.35; margin: 0 0 6px; font-variant-numeric: tabular-nums; }
    .detail { font-size: 13px; color: var(--muted); line-height: 1.45; margin: 0; font-variant-numeric: tabular-nums; }
    .alert-item { padding: 11px 12px; border-radius: 10px; background: #FAF9F6; border: 1px solid var(--line); border-left: 3.5px solid var(--teal); font-size: 13px; line-height: 1.45; color: var(--ink); }
    .compat-card { background: #F6F5F1; border: 1px solid var(--line); border-radius: 14px; padding: 12px 14px; }
    .compat-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    .compat-title { font-size: 11px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); }
    .compat-status { font-size: 11px; font-weight: 600; color: var(--teal); }
    .compat-strip { display: flex; flex-wrap: wrap; gap: 7px; }
    .hw-badge { display: inline-flex; align-items: center; gap: 6px; background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 6px 9px; font-size: 12px; font-weight: 600; color: var(--ink); }
    .hw-icon { width: 14px; height: 14px; color: var(--teal); flex-shrink: 0; }
    .hw-role { font-size: 11px; font-weight: 500; color: var(--muted); }
    .hidden { display: none; }
  </style>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <div class="wordmark-wrap">
        <span class="wordmark">Kilo</span>
        <span class="wordmark-sub">Watt and Unit Wise</span>
      </div>
      <span class="sync-pill">Live feeds • Est. units</span>
    </header>

    <section class="card">
      <div class="card-head">
        <h1 class="card-title">Live Power Balance</h1>
        <span class="card-meta">Hybrid site</span>
      </div>
      <div class="flow-grid" id="flow-grid"></div>
    </section>

    <nav class="seg" aria-label="View mode">
      <button class="seg-btn active" id="btn-banda" onclick="switchTab('banda')">Grid &amp; Band A</button>
      <button class="seg-btn" id="btn-gen" onclick="switchTab('gen')">Battery &amp; Gen Fuel</button>
    </nav>

    <section class="card" id="panel-banda">
      <span class="rate-tag" id="banda-tariff"></span>
      <p class="headline" id="banda-headline"></p>
      <p class="detail" id="banda-sub"></p>
    </section>

    <section class="card hidden" id="panel-gen">
      <span class="rate-tag" id="gen-pill"></span>
      <p class="headline" id="gen-headline"></p>
      <p class="detail" id="gen-sub"></p>
    </section>

    <section class="card">
      <div class="card-head" style="margin-bottom:10px;">
        <h2 class="card-title">What Needs Attention</h2>
        <span class="card-meta">Actionable</span>
      </div>
      <div id="alerts-list" style="display:flex;flex-direction:column;gap:8px;"></div>
    </section>

    <footer class="compat-card" aria-label="Compatible hardware">
      <div class="compat-top">
        <span class="compat-title">Works With Inverters &amp; Smart Breakers</span>
        <span class="compat-status">Direct telemetry bridge</span>
      </div>
      <div class="compat-strip">
        <span class="hw-badge">
          <svg class="hw-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2M3.4 3.4l1.4 1.4M11.2 11.2l1.4 1.4M12.6 3.4l-1.4 1.4M4.8 11.2l-1.4 1.4"/></svg>
          Solarman <span class="hw-role">Inverter</span>
        </span>
        <span class="hw-badge">
          <svg class="hw-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M2 5h12M2 11h12M6 2l-2 3 2 3M10 8l2 3-2 3"/></svg>
          Deye / Sunsynk <span class="hw-role">Hybrid</span>
        </span>
        <span class="hw-badge">
          <svg class="hw-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="2" width="10" height="12" rx="2"/><path d="M6 6h4v4H6zM8 2v2M8 12v2"/></svg>
          Tuya CT / DIN <span class="hw-role">Breaker &amp; Load</span>
        </span>
        <span class="hw-badge">
          <svg class="hw-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 3.5L8 12.5l5.5-9"/><path d="M6 3.5L8 7l2-3.5"/></svg>
          Victron <span class="hw-role">Inverter/BMS</span>
        </span>
      </div>
    </footer>
  </div>

  <script>
    const DATA = __PAYLOAD__;

    function switchTab(mode) {
      const isBandA = mode === 'banda';
      document.getElementById('btn-banda').classList.toggle('active', isBandA);
      document.getElementById('btn-gen').classList.toggle('active', !isBandA);
      document.getElementById('panel-banda').classList.toggle('hidden', !isBandA);
      document.getElementById('panel-gen').classList.toggle('hidden', isBandA);
    }

    const f = DATA.flows;
    let batSub = 'Standby';
    if (f.battery_w < -25) {
      batSub = 'Charging at ' + Math.abs(f.battery_w) + ' W';
    } else if (f.battery_w > 25) {
      batSub = 'Supplying ' + f.battery_w + ' W';
    }

    const nodes = [
      ['Solar array', f.pv_w + ' W', 'Inverter DC/AC', false],
      ['Battery bank', f.battery_soc_pct + '%', batSub, false],
      ['Grid / Gen', f.grid_w + ' W', f.grid_present ? (f.grid_voltage_v + ' V live') : 'Offline', false],
      ['Active load', f.load_w + ' W', 'Home & appliances', true]
    ];
    document.getElementById('flow-grid').innerHTML = nodes.map(([k, v, sub, accent]) =>
      '<div class="node' + (accent ? ' accent' : '') + '"><div class="node-label">' + k + '</div><div class="node-val">' + v + '</div><div class="node-sub">' + sub + '</div></div>'
    ).join('');

    document.getElementById('banda-tariff').textContent = 'Band A • NGN ' + DATA.band_a_view.effective_tariff_ngn + '/kWh (incl. VAT)';
    document.getElementById('banda-headline').textContent = DATA.band_a_view.status_headline;
    document.getElementById('banda-sub').textContent = 'Estimated meter balance: ' + DATA.band_a_view.remaining_kwh + ' kWh';

    const g = DATA.battery_gen_view;
    document.getElementById('gen-pill').textContent = g.gen_running ? 'Generator Running' : 'Battery Reserve';
    document.getElementById('gen-headline').textContent = g.status_headline;
    document.getElementById('gen-sub').textContent = g.gen_stats
      ? ('Fuel burn: ' + g.gen_stats.liters_per_hour + ' L/hr (NGN ' + g.gen_stats.cost_per_hour_ngn + '/hr • ' + g.gen_stats.grid_comparison_multiplier + 'x grid rate)')
      : ('Battery cell temp: ' + (g.battery_temp_c ?? 'N/A') + ' C');

    document.getElementById('alerts-list').innerHTML = DATA.alerts.map(a =>
      '<div class="alert-item">' + a.message + '</div>'
    ).join('');
  </script>
</body>
</html>
"""


class PreviewHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        html = HTML_PAGE.replace("__PAYLOAD__", json.dumps(sample_payload())).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8080), PreviewHandler)
    print("Kilo UI Preview running at http://127.0.0.1:8080 (Press Ctrl+C to stop)")
    server.serve_forever()
