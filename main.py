import asyncio
import os
from typing import Any, Dict, List
try:
    import asyncpg
except ImportError:
    asyncpg = None

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*args, **kwargs):
        return None
from adapters.solarman import SolarmanAdapter
from adapters.tuya import TuyaClampAdapter
from models.telemetry import CanonicalTelemetry
from services.savings_engine import NigeriaSavingsEngine, SiteEnergyConfig

load_dotenv()


async def save_telemetry(pool: asyncpg.Pool, data: CanonicalTelemetry) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO telemetry_readings (
                time, site_id, vendor, device_sn, pv_power_w, load_power_w,
                grid_power_w, grid_voltage_v, grid_present, battery_power_w,
                battery_soc_pct, battery_voltage_v, battery_temp_c, fault_codes
            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
            """,
            data.timestamp_utc,
            data.site_id,
            data.vendor,
            data.device_sn,
            data.pv_power_w,
            data.load_power_w,
            data.grid_power_w,
            data.grid_voltage_v,
            data.grid_present,
            data.battery_power_w,
            data.battery_soc_pct,
            data.battery_voltage_v,
            data.battery_temp_c,
            data.fault_codes,
        )


def build_dashboard_snapshot(
    telemetry: CanonicalTelemetry,
    engine: NigeriaSavingsEngine,
    remaining_meter_kwh: float = 6.5,
    avg_hourly_grid_kw: float = 1.2,
    gen_running: bool = False,
    current_gen_kw: float = 0.0,
) -> Dict[str, Any]:
    soc = telemetry.battery_soc_pct if telemetry.battery_soc_pct is not None else 50.0
    dispatch = engine.evaluate_dispatch_recommendation(
        remaining_meter_kwh=remaining_meter_kwh,
        avg_hourly_grid_kw=avg_hourly_grid_kw,
        battery_soc_pct=soc,
        gen_running=gen_running,
        current_gen_kw=current_gen_kw,
    )
    hours_left = (
        round(remaining_meter_kwh / avg_hourly_grid_kw, 1)
        if avg_hourly_grid_kw > 0.05
        else None
    )
    gen_stats = (
        engine.estimate_generator_fuel_burn(current_gen_kw)
        if gen_running
        else None
    )

    return {
        "flows": {
            "pv_w": round(telemetry.pv_power_w, 1),
            "battery_w": round(telemetry.battery_power_w, 1),
            "battery_soc_pct": soc,
            "grid_w": round(telemetry.grid_power_w, 1),
            "grid_voltage_v": round(telemetry.grid_voltage_v, 1),
            "grid_present": telemetry.grid_present,
            "load_w": round(telemetry.load_power_w, 1),
        },
        "band_a_view": {
            "effective_tariff_ngn": dispatch["effective_grid_tariff_ngn"],
            "remaining_kwh": remaining_meter_kwh,
            "estimated_hours_left": hours_left,
            "status_headline": (
                f"Grid active ({telemetry.grid_voltage_v:.0f}V) • ~{hours_left} hrs of Band A units left"
                if telemetry.grid_present and hours_left is not None
                else "Grid offline • Running on hybrid backup"
            ),
        },
        "battery_gen_view": {
            "battery_soc_pct": soc,
            "battery_temp_c": telemetry.battery_temp_c,
            "gen_running": gen_running,
            "gen_stats": gen_stats,
            "status_headline": (
                f"Gen at {gen_stats['load_pct']}% load • ₦{gen_stats['effective_cost_per_kwh_ngn']}/kWh"
                if gen_running and gen_stats
                else f"Battery at {soc:.0f}% • Warranty guard active"
            ),
        },
        "alerts": dispatch["alerts"],
    }


async def poll_once(pool: asyncpg.Pool, solarman: SolarmanAdapter, tuya: TuyaClampAdapter) -> List[Dict[str, Any]]:
    snapshots: List[Dict[str, Any]] = []
    default_engine = NigeriaSavingsEngine(
        SiteEnergyConfig(
            tariff_band="A",
            base_tariff_ngn_per_kwh=209.50,
            gen_rated_kva=10.0,
            fuel_type="petrol",
            fuel_price_ngn=1050.0,
        )
    )

    async with pool.acquire() as conn:
        devices = await conn.fetch("SELECT * FROM device_integrations WHERE is_active = TRUE")

    for dev in devices:
        try:
            creds = dev["encrypted_credentials"]
            if dev["vendor"] == "solarman":
                token = await solarman.get_access_token(
                    creds["email"], creds["password"], creds.get("org_id")
                )
                reading = await solarman.fetch_telemetry(
                    str(dev["site_id"]), token, dev["external_device_id"]
                )
            elif dev["vendor"] == "tuya":
                reading = tuya.fetch_telemetry(
                    str(dev["site_id"]),
                    dev["external_device_id"],
                    creds.get("circuit_role", "grid_incomer"),
                )
            else:
                continue

            await save_telemetry(pool, reading)
            snapshots.append(build_dashboard_snapshot(reading, default_engine))
        except Exception as exc:
            print(f"[ERROR] Failed polling {dev['vendor']} ({dev['external_device_id']}): {exc}")

    return snapshots


async def poll_loop() -> None:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL is not set in .env")

    pool = await asyncpg.create_pool(dsn=db_url)
    solarman = SolarmanAdapter(
        os.getenv("SOLARMAN_APP_ID", ""), os.getenv("SOLARMAN_APP_SECRET", "")
    )
    tuya = TuyaClampAdapter(
        os.getenv("TUYA_ACCESS_ID", ""), os.getenv("TUYA_ACCESS_SECRET", "")
    )

    try:
        while True:
            await poll_once(pool, solarman, tuya)
            await asyncio.sleep(120)
    finally:
        await pool.close()


if __name__ == "__main__":
    asyncio.run(poll_loop())
