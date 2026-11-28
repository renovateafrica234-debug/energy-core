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
      --ink: #0F2421;
      --muted: #526360;
      --teal: #004D40;
      --lemon: #D4E157;
      --border: #E3E7E5;
    }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--ink); padding: 14px 16px 24px; }
    .wrap { max-width: 520px; margin: 0 auto; display: flex; flex-direction: column; gap: 12px; }
    .topbar { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; padding: 2px 4px; }
    .brand-group { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
    .brand { font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }
    .tagline { font-size: 12px; font-weight: 500; color: var(--muted); }
    .trust-note { font-size: 11px; color: var(--muted); text-align: right; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 16px; }
    .eyebrow { font-size: 11px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }
    .hero-title { font-size: 18px; font-weight: 600; margin: 0 0 12px; }
    .flow-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
    .node { border: 1px solid var(--border); border-radius: 14px; padding: 11px 12px; background: #FCFBF8; }
    .node-label { font-size: 12px; color: var(--muted); }
    .node-val { font-size: 18px; font-weight: 700; margin-top: 3px; }
    .node-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
    .toggle-bar { display: flex; gap: 6px; background: #E6ECE9; border: 1px solid #D5DDD9; padding: 5px; border-radius: 999px; }
    .tab-btn { flex: 1; border: 0; border-radius: 999px; padding: 9px 12px; font-size: 13px; font-weight: 600; cursor: pointer; background: transparent; color: var(--ink); }
    .tab-btn.active { background: var(--teal); color: #FFFFFF; }
    .pill { display: inline-block; background: var(--lemon); color: var(--ink); font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 999px; margin-bottom: 8px; }
    .status-line { font-size: 16px; font-weight: 600; line-height: 1.35; margin: 0 0 6px; }
    .sub-line { font-size: 13px; color: var(--muted); margin: 0; }
    .alert { border-left: 4px solid var(--teal); background: #F4F8F7; padding: 11px 12px; border-radius: 12px; font-size: 13px; line-height: 1.4; }
    .hidden { display: none; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <div class="brand-group">
        <span class="brand">Kilo</span>
        <span class="tagline">Watt and Unit Wise</span>
      </div>
      <span class="trust-note">Live telemetry • Est. units</span>
    </div>

    <div class="card">
      <div class="eyebrow">Live Energy Flow • Hybrid Site</div>
      <h1 class="hero-title">Power Routing Overview</h1>
      <div class="flow-grid" id="flow-grid"></div>
    </div>

    <div class="toggle-bar" role="tablist">
      <button class="tab-btn active" id="btn-banda" onclick="switchTab('banda')">Grid &amp; Band A</button>
      <button class="tab-btn" id="btn-gen" onclick="switchTab('gen')">Battery &amp; Gen Fuel</button>
    </div>

    <div class="card" id="panel-banda">
      <span class="pill" id="banda-tariff"></span>
      <p class="status-line" id="banda-headline"></p>
      <p class="sub-line" id="banda-sub"></p>
    </div>

    <div class="card hidden" id="panel-gen">
      <span class="pill" id="gen-pill"></span>
      <p class="status-line" id="gen-headline"></p>
      <p class="sub-line" id="gen-sub"></p>
    </div>

    <div class="card">
      <div class="eyebrow">Smart Savings &amp; Protection Alerts</div>
      <div id="alerts-list" style="display:flex;flex-direction:column;gap:8px;"></div>
    </div>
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
    let batSub = 'Idle';
    if (f.battery_w < -25) {
      batSub = `Charging • ${Math.abs(f.battery_w)} W`;
    } else if (f.battery_w > 25) {
      batSub = `Discharging • ${f.battery_w} W`;
    }

    const nodes = [
      ['Solar PV', `${f.pv_w} W`, 'Live inverter input'],
      ['Battery', `${f.battery_soc_pct}%`, batSub],
      ['Grid / Gen', `${f.grid_w} W`, f.grid_present ? `Grid active • ${f.grid_voltage_v} V` : 'Grid offline'],
      ['Home / Shop Load', `${f.load_w} W`, 'Current draw']
    ];
    document.getElementById('flow-grid').innerHTML = nodes.map(([k, v, sub]) =>
      `<div class="node"><div class="node-label">${k}</div><div class="node-val">${v}</div><div class="node-sub">${sub}</div></div>`
    ).join('');

    document.getElementById('banda-tariff').textContent = `Band A • ₦${DATA.band_a_view.effective_tariff_ngn}/kWh (incl. VAT)`;
    document.getElementById('banda-headline').textContent = DATA.band_a_view.status_headline;
    document.getElementById('banda-sub').textContent = `Est. prepaid credit: ${DATA.band_a_view.remaining_kwh} kWh`;

    const g = DATA.battery_gen_view;
    document.getElementById('gen-pill').textContent = g.gen_running ? 'Generator Active' : 'Battery Mode';
    document.getElementById('gen-headline').textContent = g.status_headline;
    document.getElementById('gen-sub').textContent = g.gen_stats
      ? `Burn rate: ${g.gen_stats.liters_per_hour} L/hr (₦${g.gen_stats.cost_per_hour_ngn}/hr • ${g.gen_stats.grid_comparison_multiplier}x grid cost)`
      : `Cell temp: ${g.battery_temp_c ?? 'N/A'}°C`;

    document.getElementById('alerts-list').innerHTML = DATA.alerts.map(a =>
      `<div class="alert">${a.message}</div>`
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
