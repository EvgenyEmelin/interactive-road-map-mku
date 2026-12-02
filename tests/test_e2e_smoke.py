import httpx
import pytest

BASE_URL = "http://localhost:5173/api"

SAMPLE_PDF = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Count 0>>endobj\n"
    b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n0000000052 00000 n \n"
    b"trailer<</Size 3/Root 1 0 R>>\nstartxref\n95\n%%EOF"
)


@pytest.mark.asyncio
async def test_full_road_atlas_workflow():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # 1. Создаем дорогу
        road_payload = {
            "name": "Тестовая магистраль",
            "road_type": "arterial",
            "notes": "Создано автотестом",
            "geometry": {
                "type": "LineString",
                "coordinates": [[37.6170, 55.7550], [37.6180, 55.7560]],
            },
        }
        r_road = await client.post("/roads", json=road_payload)
        assert r_road.status_code == 201, r_road.text
        road = r_road.json()
        road_id = road["id"]
        assert road["length_m"] > 0

        try:
            # 2. Создаем переход без road_id (проверяем автопривязку по KNN)
            cw_payload = {
                "geometry": {"type": "Point", "coordinates": [37.6175, 55.7555]},
                "kind": "regulated",
                "has_markings": True,
                "has_lighting": True,
            }
            r_cw = await client.post("/crosswalks", json=cw_payload)
            assert r_cw.status_code == 201, r_cw.text
            crosswalk = r_cw.json()
            assert crosswalk["road_id"] == road_id

            # 3. Создаем светофор без road_id (проверяем автопривязку по KNN)
            tl_payload = {
                "geometry": {"type": "Point", "coordinates": [37.6176, 55.7556]},
                "kind": "pedestrian",
                "has_sound_signal": True,
            }
            r_tl = await client.post("/traffic-lights", json=tl_payload)
            assert r_tl.status_code == 201, r_tl.text
            traffic_light = r_tl.json()
            assert traffic_light["road_id"] == road_id

            # 4. Загружаем PDF-документ к дороге
            files = {"file": ("passport.pdf", SAMPLE_PDF, "application/pdf")}
            data = {"title": "Паспорт дороги", "doc_type": "passport"}
            r_doc = await client.post(f"/roads/{road_id}/documents", files=files, data=data)
            assert r_doc.status_code == 201, r_doc.text
            doc = r_doc.json()
            doc_id = doc["id"]

            # 5. Скачиваем PDF обратно и сверяем содержимое
            r_dl = await client.get(f"/documents/{doc_id}/download")
            assert r_dl.status_code == 200
            assert r_dl.content == SAMPLE_PDF

            # 6. Удаляем созданные объекты
            assert (await client.delete(f"/documents/{doc_id}")).status_code == 204
            assert (
                await client.delete(f"/traffic-lights/{traffic_light['id']}")
            ).status_code == 204
            assert (await client.delete(f"/crosswalks/{crosswalk['id']}")).status_code == 204

        finally:
            assert (await client.delete(f"/roads/{road_id}")).status_code == 204
