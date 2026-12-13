"""Юнит-тесты генерации ведомостей .xlsx (services/infrastructure/app/export.py)."""

from datetime import datetime
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from openpyxl import load_workbook

from services.infrastructure.app import export


def _crosswalk(**overrides):
    data = dict(
        road_id=None,
        geometry=SimpleNamespace(coordinates=[37.6170, 55.7550]),
        crossing_level="at_grade",
        kind="unregulated",
        lanes_count=4,
        width_m=3.0,
        length_m=10.0,
        safety_island="none",
        t7_beacon="none",
        has_speed_bump=False,
        has_guardrails=False,
        has_lighting=False,
        lighting_working=True,
        has_projection_lighting=False,
        near_school=False,
        traffic_intensity="high",
        has_markings=True,
        notes="заметка",
        created_at=datetime.now(),
    )
    data.update(overrides)
    return SimpleNamespace(**data)


def _traffic_light(**overrides):
    data = dict(
        intersection_name="Перекрёсток А — Б",
        road_id=None,
        secondary_road_id=None,
        geometry=SimpleNamespace(coordinates=[37.6170, 55.7550]),
        kind="combined",
        location_type="cross_x",
        work_mode="continuous",
        control_type="local_fixed",
        light_source="led",
        technical_condition="ok",
        aperture_mm=200,
        support_type="straight",
        support_material="galvanized",
        controller_brand_model="Свар",
        controller_year=2020,
        has_countdown_timer=True,
        has_yield_pedestrian_sign=False,
        has_led_contours=False,
        cable_laying="underground",
        cable_condition="good",
        backup_power="none",
        near_school=False,
        has_sound_signal=True,
        has_vibro_module=False,
        has_night_quiet_mode=False,
        tvp_count=2,
        notes="",
        created_at=datetime.now(),
    )
    data.update(overrides)
    return SimpleNamespace(**data)


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------


class TestHelpers:
    def test_crosswalk_gost_issue_no_island(self):
        cw = _crosswalk()
        assert export.crosswalk_gost_issue(cw) == (
            "Нерегулируемый переход >= 4 полос без островка безопасности"
        )

    def test_crosswalk_gost_issue_school_no_t7(self):
        cw = _crosswalk(
            kind="unregulated",
            lanes_count=2,
            near_school=True,
            t7_beacon="none",
            has_lighting=False,
        )
        assert export.crosswalk_gost_issue(cw) == "Переход у школы без светофора Т.7"

    def test_crosswalk_gost_issue_lighting_broken(self):
        cw = _crosswalk(kind="regulated", has_lighting=True, lighting_working=False)
        assert export.crosswalk_gost_issue(cw) == "Стационарное освещение неисправно"

    def test_crosswalk_gost_issue_multiple(self):
        cw = _crosswalk(
            kind="unregulated",
            lanes_count=5,
            safety_island="none",
            near_school=True,
            t7_beacon="none",
            has_lighting=True,
            lighting_working=False,
        )
        issue = export.crosswalk_gost_issue(cw)
        assert "Нерегулируемый переход" in issue
        assert "Переход у школы без светофора Т.7" in issue
        assert "Стационарное освещение неисправно" in issue

    def test_crosswalk_gost_issue_none(self):
        cw = _crosswalk(
            kind="regulated",
            lanes_count=2,
            safety_island="constructive",
            near_school=False,
            has_lighting=False,
        )
        assert export.crosswalk_gost_issue(cw) is None

    def test_traffic_light_gost_issue_minor(self):
        tl = _traffic_light(technical_condition="minor_repair")
        assert export.traffic_light_gost_issue(tl) == "Требуется текущий ремонт"

    def test_traffic_light_gost_issue_major(self):
        tl = _traffic_light(technical_condition="major_reconstruction")
        assert export.traffic_light_gost_issue(tl) == "Требуется капитальная реконструкция"

    def test_traffic_light_gost_issue_ok(self):
        tl = _traffic_light(technical_condition="ok")
        assert export.traffic_light_gost_issue(tl) is None

    def test_label(self):
        assert export._label(None, {"a": "b"}) == ""
        assert export._label("a", {"a": "язык"}) == "язык"
        assert export._label("unknown", {"a": "б"}) == "unknown"

    def test_bool_ru(self):
        assert export._bool_ru(True) == "Да"
        assert export._bool_ru(False) == "Нет"

    def test_fmt_coords(self):
        item = SimpleNamespace(geometry=SimpleNamespace(coordinates=[37.6170, 55.7550]))
        assert export._fmt_coords(item) == "55.755000, 37.617000"

    def test_fmt_coords_no_geometry(self):
        assert export._fmt_coords(SimpleNamespace()) == ""
        assert export._fmt_coords(SimpleNamespace(geometry=None)) == ""


# ---------------------------------------------------------------------------
# build_crosswalks_sheet / build_traffic_lights_sheet
# ---------------------------------------------------------------------------


class TestBuildSheets:
    def test_build_crosswalks_sheet(self):
        ws = export.Workbook().active
        cw = _crosswalk(road_id=None)
        export.build_crosswalks_sheet(ws, [cw], {})

        col_count = len(export.CROSSWALK_COLUMNS)
        headers = [ws.cell(row=1, column=c).value for c in range(1, col_count + 1)]
        assert headers == export.CROSSWALK_COLUMNS
        # первая строка данных (row 2)
        assert ws.cell(row=2, column=1).value == ""
        assert ws.cell(row=2, column=2).value == "55.755000, 37.617000"

    def test_build_crosswalks_sheet_with_road_name(self):
        ws = export.Workbook().active
        cw = _crosswalk(road_id="road-1")
        export.build_crosswalks_sheet(ws, [cw], {"road-1": "Основная магистраль"})

        assert ws.cell(row=2, column=1).value == "Основная магистраль"
        issue_col = len(export.CROSSWALK_COLUMNS)
        # 4 полос, без островка -> замечание
        assert "Нерегулируемый переход" in ws.cell(row=2, column=issue_col).value

    def test_build_traffic_lights_sheet(self):
        ws = export.Workbook().active
        tl = _traffic_light(road_id=None, secondary_road_id=None)
        export.build_traffic_lights_sheet(ws, [tl], {})

        col_count = len(export.TRAFFIC_LIGHT_COLUMNS)
        headers = [ws.cell(row=1, column=c).value for c in range(1, col_count + 1)]
        assert headers == export.TRAFFIC_LIGHT_COLUMNS
        assert ws.cell(row=2, column=1).value == "Перекрёсток А — Б"

    def test_build_traffic_lights_sheet_issue(self):
        ws = export.Workbook().active
        tl = _traffic_light(technical_condition="major_reconstruction")
        export.build_traffic_lights_sheet(ws, [tl], {})
        issue_col = len(export.TRAFFIC_LIGHT_COLUMNS)
        assert (
            ws.cell(row=2, column=issue_col).value == "Требуется капитальная реконструкция"
        )


# ---------------------------------------------------------------------------
# generate_crosswalks_xlsx / generate_traffic_lights_xlsx
# ---------------------------------------------------------------------------


class TestGenerateXlsx:
    async def test_generate_crosswalks_xlsx(self):
        cw = _crosswalk(road_id=None)
        with patch(
            "services.infrastructure.app.export._fetch_road_names",
            return_value={},
        ):
            content = await export.generate_crosswalks_xlsx([cw])

        assert isinstance(content, bytes)
        wb = load_workbook(BytesIO(content))
        assert wb.active.title == "Пешеходные переходы"
        assert wb.active.cell(row=2, column=2).value == "55.755000, 37.617000"

    async def test_generate_crosswalks_xlsx_road_names(self):
        cw = _crosswalk(road_id="road-1")
        with patch(
            "services.infrastructure.app.export._fetch_road_names",
            return_value={"road-1": "Основная магистраль"},
        ):
            content = await export.generate_crosswalks_xlsx([cw])

        wb = load_workbook(BytesIO(content))
        assert wb.active.cell(row=2, column=1).value == "Основная магистраль"

    async def test_generate_traffic_lights_xlsx(self):
        tl = _traffic_light(road_id=None, secondary_road_id=None)
        with patch(
            "services.infrastructure.app.export._fetch_road_names",
            return_value={},
        ):
            content = await export.generate_traffic_lights_xlsx([tl])

        assert isinstance(content, bytes)
        wb = load_workbook(BytesIO(content))
        assert wb.active.title == "Светофорные объекты"
        assert wb.active.cell(row=2, column=1).value == "Перекрёсток А — Б"

    async def test_generate_traffic_lights_xlsx_secondary_road(self):
        tl = _traffic_light(road_id="road-1", secondary_road_id="road-2")
        with patch(
            "services.infrastructure.app.export._fetch_road_names",
            return_value={"road-1": "Ул. А", "road-2": "Ул. Б"},
        ):
            content = await export.generate_traffic_lights_xlsx([tl])

        wb = load_workbook(BytesIO(content))
        assert wb.active.cell(row=2, column=2).value == "Ул. А"
        assert wb.active.cell(row=2, column=3).value == "Ул. Б"

    async def test_generate_xlsx_is_valid_openpyxl(self):
        cw = _crosswalk()
        with patch(
            "services.infrastructure.app.export._fetch_road_names", return_value={}
        ):
            content = await export.generate_crosswalks_xlsx([cw])

        # должен открываться без ошибок и содержать хотя бы одну строку данных
        wb = load_workbook(BytesIO(content))
        ws = wb.active
        assert ws.max_row >= 2


