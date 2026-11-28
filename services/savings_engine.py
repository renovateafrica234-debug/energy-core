from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class SiteEnergyConfig:
    tariff_band: str                  # 'A', 'B', 'C', 'D', 'E'
    base_tariff_ngn_per_kwh: float    # e.g., 209.50 for Band A
    vat_rate: float = 0.075           # 7.5% Nigerian VAT
    gen_rated_kva: float = 10.0
    gen_power_factor: float = 0.8
    fuel_type: str = "petrol"         # 'petrol' | 'diesel'
    fuel_price_ngn: float = 1050.0    # NGN per liter


class NigeriaSavingsEngine:
    def __init__(self, config: SiteEnergyConfig):
        self.cfg = config

    @property
    def effective_grid_tariff_ngn(self) -> float:
        return round(self.cfg.base_tariff_ngn_per_kwh * (1.0 + self.cfg.vat_rate), 2)

    def estimate_generator_fuel_burn(self, gen_load_kw: float) -> Dict[str, Any]:
        rated_kw = self.cfg.gen_rated_kva * self.cfg.gen_power_factor
        load_ratio = max(0.0, min(gen_load_kw / rated_kw, 1.1))

        full_load_l_per_hr = rated_kw * (0.35 if self.cfg.fuel_type == "petrol" else 0.28)
        no_load_l_per_hr = 0.28 * full_load_l_per_hr

        liters_per_hr = no_load_l_per_hr + (full_load_l_per_hr - no_load_l_per_hr) * load_ratio
        cost_per_hr_ngn = liters_per_hr * self.cfg.fuel_price_ngn
        cost_per_kwh_ngn = (cost_per_hr_ngn / gen_load_kw) if gen_load_kw > 0.2 else float("inf")

        return {
            "load_pct": round(load_ratio * 100, 1),
            "liters_per_hour": round(liters_per_hr, 2),
            "cost_per_hour_ngn": round(cost_per_hr_ngn, 2),
            "effective_cost_per_kwh_ngn": round(cost_per_kwh_ngn, 2),
            "grid_comparison_multiplier": (
                round(cost_per_kwh_ngn / self.effective_grid_tariff_ngn, 1)
                if gen_load_kw > 0.2
                else None
            ),
        }

    def evaluate_dispatch_recommendation(
        self,
        remaining_meter_kwh: float,
        avg_hourly_grid_kw: float,
        battery_soc_pct: float,
        gen_running: bool,
        current_gen_kw: float,
    ) -> Dict[str, Any]:
        alerts = []

        if avg_hourly_grid_kw > 0.05:
            hours_left = remaining_meter_kwh / avg_hourly_grid_kw
            if hours_left < 8.0:
                alerts.append({
                    "type": "LOW_METER_UNITS",
                    "severity": "high",
                    "message": (
                        f"Prepaid meter has ~{remaining_meter_kwh:.1f} kWh left "
                        f"(~{hours_left:.1f} hrs at current load). Top up before evening peak."
                    ),
                })

        if gen_running:
            gen_stats = self.estimate_generator_fuel_burn(current_gen_kw)
            if gen_stats["load_pct"] < 45.0 and battery_soc_pct < 85.0:
                optimal_kw = (self.cfg.gen_rated_kva * self.cfg.gen_power_factor) * 0.75
                optimal_stats = self.estimate_generator_fuel_burn(optimal_kw)
                savings_per_kwh = gen_stats["effective_cost_per_kwh_ngn"] - optimal_stats["effective_cost_per_kwh_ngn"]
                alerts.append({
                    "type": "GEN_INEFFICIENT_LOAD",
                    "severity": "medium",
                    "message": (
                        f"Generator running at {gen_stats['load_pct']}% load "
                        f"(₦{gen_stats['effective_cost_per_kwh_ngn']}/kWh). Enable fast battery charging "
                        f"to push load toward 75% and cut fuel cost by ₦{savings_per_kwh:.0f}/kWh, then shut off."
                    ),
                })

        return {
            "effective_grid_tariff_ngn": self.effective_grid_tariff_ngn,
            "alerts": alerts,
        }
