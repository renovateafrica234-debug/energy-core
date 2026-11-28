from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


class CanonicalTelemetry(BaseModel):
    site_id: str
    vendor: str  # 'solarman' | 'tuya'
    device_sn: str
    timestamp_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    pv_power_w: float = 0.0
    load_power_w: float = 0.0
    grid_power_w: float = 0.0
    grid_voltage_v: float = 0.0
    grid_present: bool = False
    battery_power_w: float = 0.0  # negative = charging, positive = discharging
    battery_soc_pct: Optional[float] = None
    battery_voltage_v: Optional[float] = None
    battery_temp_c: Optional[float] = None
    fault_codes: List[str] = Field(default_factory=list)
