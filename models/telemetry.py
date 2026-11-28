from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class CanonicalTelemetry:
    site_id: str
    vendor: str
    device_sn: str
    pv_power_w: float = 0.0
    load_power_w: float = 0.0
    grid_power_w: float = 0.0
    grid_voltage_v: float = 0.0
    grid_present: bool = False
    battery_power_w: float = 0.0
    battery_soc_pct: Optional[float] = None
    battery_voltage_v: Optional[float] = None
    battery_temp_c: Optional[float] = None
    fault_codes: List[str] = field(default_factory=list)
    timestamp_utc: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["timestamp_utc"] = self.timestamp_utc.isoformat()
        return data
