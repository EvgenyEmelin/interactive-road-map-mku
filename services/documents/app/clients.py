import uuid

import httpx

from .config import settings


class RoadsClient:
    async def exists(self, road_id: uuid.UUID) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                r = await client.get(f"{settings.roads_url}/roads/{road_id}")
                return r.status_code == 200
        except httpx.HTTPError:
            return False
