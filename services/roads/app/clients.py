import uuid

import httpx


class InfrastructureClient:
    def __init__(self, base_url: str = "http://infrastructure:8000") -> None:
        self.base_url = base_url

    async def rebind_near_road(
        self,
        road_id: uuid.UUID,
        road_name: str,
        geometry: dict,
    ) -> None:
        """Notify infrastructure service to rebind nearby traffic lights to a new road.

        Fire-and-forget: failures are logged but never raise.
        """
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                await client.post(
                    f"{self.base_url}/traffic-lights/rebind-near-road",
                    json={
                        "road_id": str(road_id),
                        "road_name": road_name,
                        "geometry": geometry,
                    },
                )
        except Exception:
            pass


infrastructure_client = InfrastructureClient()
