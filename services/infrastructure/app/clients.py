import os
import uuid

import httpx


class RoadsClient:
    """Тонкий клиент к roads-service."""

    def __init__(self) -> None:
        self.base_url = (
            os.getenv("ROADS_SERVICE_URL") or os.getenv("ROADS_URL") or "http://roads:8000"
        ).rstrip("/")

    async def exists(self, road_id: uuid.UUID) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                r = await client.get(f"{self.base_url}/roads/{road_id}")
                return r.status_code == 200
        except httpx.HTTPError:
            return False

    async def find_nearest(
        self, lon: float, lat: float, max_distance_m: float = 50.0
    ) -> uuid.UUID | None:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                r = await client.get(
                    f"{self.base_url}/roads/nearest",
                    params={"lon": lon, "lat": lat, "max_distance_m": max_distance_m},
                )
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, list) and len(data) > 0:
                        first = data[0]
                        if isinstance(first, str):
                            return uuid.UUID(first)
                        if isinstance(first, dict) and first.get("road_id"):
                            return uuid.UUID(str(first["road_id"]))
                    elif isinstance(data, dict) and data.get("road_id"):
                        return uuid.UUID(str(data["road_id"]))
        except Exception as e:
            print(f"[RoadsClient.find_nearest error] {e}", flush=True)
        return None

    async def find_nearest_roads(
        self, lon: float, lat: float, max_distance_m: float = 50.0
    ) -> list[uuid.UUID] | None:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                r = await client.get(
                    f"{self.base_url}/roads/nearest",
                    params={"lon": lon, "lat": lat, "max_distance_m": max_distance_m},
                )
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, list) and len(data) > 0:
                        result: list[uuid.UUID] = []
                        for item in data:
                            if isinstance(item, str):
                                result.append(uuid.UUID(item))
                            elif isinstance(item, dict) and item.get("road_id"):
                                result.append(uuid.UUID(str(item["road_id"])))
                        return result or None
        except Exception as e:
            print(f"[RoadsClient.find_nearest_roads error] {e}", flush=True)
        return None

    async def get_road(self, road_id: uuid.UUID) -> dict | None:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                r = await client.get(f"{self.base_url}/roads/{road_id}")
                if r.status_code == 200:
                    return r.json()
        except Exception as e:
            print(f"[RoadsClient.get_road error] {e}", flush=True)
        return None
