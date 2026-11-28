import hashlib
from typing import Any, Dict, Optional
try:
    import httpx
except ImportError:
    httpx = None
from models.telemetry import CanonicalTelemetry


class SolarmanAdapter:
    BASE_URL = "https://globalapi.solarmanpv.com"

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret

    @staticmethod
    def _sha256(plain_password: str) -> str:
        return hashlib.sha256(plain_password.encode("utf-8")).hexdigest()

    async def get_access_token(self, email: str, password: str, org_id: Optional[str] = None) -> str:
        url = f"{self.BASE_URL}/account/v1.0/token"
        params = {"appId": self.app_id, "language": "en"}
        payload: Dict[str, Any] = {
            "appSecret": self.app_secret,
            "email": email,
            "password": self._sha256(password),
        }
        if org_id:
            payload["orgId"] = org_id

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, params=params, json=payload)
            resp.raise_for_status()
            data = resp.json()
            if not data.get("success"):
                raise RuntimeError(f"Solarman auth failed: {data.get('msg')}")
            return data["access_token"]

    async def fetch_telemetry(self, site_id: str, token: str, device_sn: str) -> CanonicalTelemetry:
        url = f"{self.BASE_URL}/device/v1.0/currentData"
        headers = {
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                url,
                params={"language": "en"},
                headers=headers,
                json={"deviceSn": device_sn},
            )
            resp.raise_for_status()
            raw = resp.json()

        if not raw.get("success"):
            raise RuntimeError(f"Solarman device read error ({device_sn}): {raw.get('msg')}")

        points = {item["key"]: item.get("value") for item in raw.get("dataList", [])}

        pv1 = float(points.get("DP1", points.get("PV1_P", 0)) or 0)
        pv2 = float(points.get("DP2", points.get("PV2_P", 0)) or 0)
        grid_v = float(points.get("AV1", points.get("G_V_L1", 0)) or 0)
        grid_w = float(points.get("PG1", points.get("E_Puse_t1", 0)) or 0)
        load_w = float(points.get("E_Puse_t2", points.get("LOAD_P", 0)) or 0)
        bat_w = float(points.get("PB1", points.get("B_P1", 0)) or 0)
        bat_soc = points.get("B_left_cap1") or points.get("SOC")
        bat_v = points.get("BV1") or points.get("B_V1")
        bat_temp = points.get("BT1") or points.get("B_T1")

        return CanonicalTelemetry(
            site_id=site_id,
            vendor="solarman",
            device_sn=device_sn,
            pv_power_w=pv1 + pv2,
            load_power_w=load_w,
            grid_power_w=grid_w,
            grid_voltage_v=grid_v,
            grid_present=grid_v > 140.0,
            battery_power_w=bat_w,
            battery_soc_pct=float(bat_soc) if bat_soc is not None else None,
            battery_voltage_v=float(bat_v) if bat_v is not None else None,
            battery_temp_c=float(bat_temp) if bat_temp is not None else None,
        )
