from typing import Dict
try:
    from tuya_connector import TuyaOpenAPI
except ImportError:
    TuyaOpenAPI = None
from models.telemetry import CanonicalTelemetry


class TuyaClampAdapter:
    # Central Europe endpoint is standard for Nigerian Tuya IoT accounts
    ENDPOINT = "https://openapi.tuyaeu.com"

    def __init__(self, access_id: str, access_secret: str):
        self.api = TuyaOpenAPI(self.ENDPOINT, access_id, access_secret)
        self.api.connect()

    def fetch_telemetry(
        self,
        site_id: str,
        device_id: str,
        circuit_role: str = "grid_incomer",
    ) -> CanonicalTelemetry:
        """
        circuit_role: 'grid_incomer' | 'total_load' | 'generator_incomer'
        """
        response = self.api.get(f"/v1.0/iot-03/devices/{device_id}/status")
        if not response.get("success"):
            raise RuntimeError(f"Tuya status error ({device_id}): {response.get('msg')}")

        dp_map: Dict[str, object] = {
            item["code"]: item["value"] for item in response.get("result", [])
        }

        raw_v = float(dp_map.get("cur_voltage", 0) or 0)
        voltage_v = raw_v / 10.0 if raw_v > 500 else raw_v

        raw_p = float(dp_map.get("cur_power", dp_map.get("power_a", 0)) or 0)
        power_w = raw_p / 10.0 if raw_p > 10000 else raw_p

        grid_w = power_w if circuit_role == "grid_incomer" else 0.0
        load_w = power_w if circuit_role == "total_load" else 0.0

        return CanonicalTelemetry(
            site_id=site_id,
            vendor="tuya",
            device_sn=device_id,
            load_power_w=load_w,
            grid_power_w=grid_w,
            grid_voltage_v=voltage_v,
            grid_present=voltage_v > 140.0,
        )
