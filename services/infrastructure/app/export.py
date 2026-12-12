"""Генерация сводных ведомостей в формате .xlsx для инженеров ОДД."""

import io
import uuid
from typing import Any

import httpx
from openpyxl import Workbook
from openpyxl.cell.cell import Cell
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .clients import RoadsClient

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
ISSUE_FILL = PatternFill("solid", fgColor="FFC7CE")
ISSUE_FONT = Font(color="9C0006", size=10)
BORDER = Border(
    left=Side(style="thin", color="BFBFBF"),
    right=Side(style="thin", color="BFBFBF"),
    top=Side(style="thin", color="BFBFBF"),
    bottom=Side(style="thin", color="BFBFBF"),
)
WRAP_ALIGN = Alignment(wrap_text=True, vertical="top", horizontal="left")

CROSSWALK_COLUMNS = [
    "Улица",
    "Координаты",
    "Вид перехода",
    "Тип регулирования",
    "Полос движения",
    "Ширина (м)",
    "Длина (м)",
    "Островок безопасности",
    "Светофор Т.7",
    "ИДН",
    "Ограждения",
    "Освещение",
    "Освещение исправно",
    "Проекционное освещение",
    "Рядом со школой",
    "Интенсивность",
    "Разметка",
    "Примечания",
    "Замечания ГОСТ",
]

TRAFFIC_LIGHT_COLUMNS = [
    "Перекрёсток",
    "Улица 1",
    "Улица 2",
    "Координаты",
    "Тип светофора",
    "Местоположение",
    "Режим работы",
    "Тип управления",
    "Источник света",
    "Тех. состояние",
    "Диаметр светофора (мм)",
    "Тип опоры",
    "Материал опоры",
    "Контроллер (модель)",
    "Год контроллера",
    "Таймер",
    "Знак уступки",
    "Светодиодные контуры",
    "Прокладка кабеля",
    "Состояние кабеля",
    "Резервное питание",
    "Рядом со школой",
    "Звуковой сигнал",
    "Вибромодуль",
    "Ночной режим",
    "Кол-во ТВП",
    "Примечания",
    "Замечания ГОСТ",
]


def _label(value: Any, mapping: dict[str, str]) -> str:
    if value is None:
        return ""
    return mapping.get(str(value), str(value))


def _bool_ru(value: bool) -> str:
    return "Да" if value else "Нет"


def crosswalk_gost_issue(cw: Any) -> str | None:
    issues: list[str] = []
    if (
        cw.kind == "unregulated"
        and cw.lanes_count is not None
        and cw.lanes_count >= 4
        and cw.safety_island == "none"
    ):
        issues.append("Нерегулируемый переход >= 4 полос без островка безопасности")
    if cw.near_school and cw.kind == "unregulated" and cw.t7_beacon == "none":
        issues.append("Переход у школы без светофора Т.7")
    if cw.has_lighting and not cw.lighting_working:
        issues.append("Стационарное освещение неисправно")
    return "; ".join(issues) if issues else None


def traffic_light_gost_issue(tl: Any) -> str | None:
    if tl.technical_condition == "minor_repair":
        return "Требуется текущий ремонт"
    if tl.technical_condition == "major_reconstruction":
        return "Требуется капитальная реконструкция"
    return None


async def _fetch_road_names(road_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
    names: dict[uuid.UUID, str] = {}
    unique_ids = list({rid for rid in road_ids if rid is not None})
    if not unique_ids:
        return names
    client = RoadsClient()
    async with httpx.AsyncClient(timeout=5.0) as http:
        for rid in unique_ids:
            try:
                resp = await http.get(f"{client.base_url}/roads/{rid}")
                if resp.status_code == 200:
                    names[rid] = resp.json().get("name", str(rid))
                else:
                    names[rid] = str(rid)
            except Exception:
                names[rid] = str(rid)
    return names


def _style_header(ws: Any, col_count: int) -> None:
    for col in range(1, col_count + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.freeze_panes = "A2"


def _style_cell(cell: Cell, is_issue: bool = False) -> None:
    cell.border = BORDER
    cell.alignment = WRAP_ALIGN
    if is_issue:
        cell.fill = ISSUE_FILL
        cell.font = ISSUE_FONT


def _autofit(ws: Any, max_col: int) -> None:
    for col in range(1, max_col + 1):
        letter = get_column_letter(col)
        ws.column_dimensions[letter].width = 22

def _fmt_coords(item: Any) -> str:
    geom_obj = getattr(item, "geometry", None)
    if geom_obj is not None:
        coords = getattr(geom_obj, "coordinates", None)
        if not coords and isinstance(geom_obj, dict):
            coords = geom_obj.get("coordinates")
        if coords and len(coords) >= 2:
            return f"{coords[1]:.6f}, {coords[0]:.6f}"
    return ""


def build_crosswalks_sheet(
    ws: Any,
    crosswalks: list[Any],
    road_names: dict[uuid.UUID, str],
) -> None:
    for col, label in enumerate(CROSSWALK_COLUMNS, start=1):
        ws.cell(row=1, column=col, value=label)
    _style_header(ws, len(CROSSWALK_COLUMNS))

    cw_level = {"at_grade": "Наземный", "elevated": "Надземный", "underground": "Подземный"}
    cw_kind = {"regulated": "Регулируемый", "unregulated": "Нерегулируемый"}
    cw_island = {
        "none": "Нет",
        "constructive": "Есть (конструктив)",
        "markings": "Есть (разметка)",
    }
    cw_t7 = {
        "none": "Нет",
        "one_side": "Одна сторона",
        "both_sides": "Две стороны",
        "g_support": "На Г-образных опорах",
    }
    cw_intensity = {"low": "Низкая", "medium": "Средняя", "high": "Высокая"}

    for row_idx, cw in enumerate(crosswalks, start=2):
        issue_text = crosswalk_gost_issue(cw)
        vals = [
            road_names.get(cw.road_id, "") if cw.road_id else "",
            _fmt_coords(cw),
            _label(cw.crossing_level, cw_level),
            _label(cw.kind, cw_kind),
            cw.lanes_count if cw.lanes_count is not None else "",
            cw.width_m if cw.width_m is not None else "",
            cw.length_m if cw.length_m is not None else "",
            _label(cw.safety_island, cw_island),
            _label(cw.t7_beacon, cw_t7),
            _bool_ru(cw.has_speed_bump),
            _bool_ru(cw.has_guardrails),
            _bool_ru(cw.has_lighting),
            _bool_ru(cw.lighting_working),
            _bool_ru(cw.has_projection_lighting),
            _bool_ru(cw.near_school),
            _label(cw.traffic_intensity, cw_intensity),
            _bool_ru(cw.has_markings),
            cw.notes or "",
            issue_text or "",
        ]
        for col, val in enumerate(vals, start=1):
            cell = ws.cell(row=row_idx, column=col, value=val)
            _style_cell(cell, is_issue=(col == len(vals) and bool(issue_text)))

    _autofit(ws, len(CROSSWALK_COLUMNS))


def build_traffic_lights_sheet(
    ws: Any,
    traffic_lights: list[Any],
    road_names: dict[uuid.UUID, str],
) -> None:
    for col, label in enumerate(TRAFFIC_LIGHT_COLUMNS, start=1):
        ws.cell(row=1, column=col, value=label)
    _style_header(ws, len(TRAFFIC_LIGHT_COLUMNS))

    tl_kind = {
        "combined": "Транспортно-пешеходный",
        "pedestrian": "Пешеходный",
        "vehicle": "Транспортный",
        "transit": "Маршрутный",
        "reversible": "Реверсивный",
        "railway": "Ж/д переезд",
    }
    tl_loc = {
        "cross_x": "Перекрёсток Х-образный",
        "cross_t": "Перекрёсток Т-образный",
        "roundabout": "Кольцевое пересечение",
        "linear": "Линейный участок",
        "crosswalk": "Пешеходный переход",
    }
    tl_mode = {
        "continuous": "Круглосуточный",
        "night_yellow": "Ночной ЖМ",
        "seasonal": "Сезонный",
        "scheduled": "По расписанию",
    }
    tl_control = {
        "local_fixed": "Локальный (жёсткий)",
        "local_multi": "Локальный (многопрограммный)",
        "coordinated": "Координированный",
        "adaptive": "Адаптивный",
        "call_tvp": "Вызывной (ТВП)",
    }
    tl_source = {"led": "Светодиодный (LED)", "incandescent": "Ламповый"}
    tl_cond = {
        "ok": "Исправен",
        "minor_repair": "Текущий ремонт",
        "major_reconstruction": "Капитальная реконструкция",
    }

    for row_idx, tl in enumerate(traffic_lights, start=2):
        issue_text = traffic_light_gost_issue(tl)
        vals = [
            tl.intersection_name or "",
            road_names.get(tl.road_id, "") if tl.road_id else "",
            road_names.get(tl.secondary_road_id, "") if tl.secondary_road_id else "",
            _fmt_coords(tl),
            _label(tl.kind, tl_kind),
            _label(tl.location_type, tl_loc),
            _label(tl.work_mode, tl_mode),
            _label(tl.control_type, tl_control),
            _label(tl.light_source, tl_source),
            _label(tl.technical_condition, tl_cond),
            tl.aperture_mm,
            tl.support_type,
            tl.support_material,
            tl.controller_brand_model or "",
            tl.controller_year if tl.controller_year is not None else "",
            _bool_ru(tl.has_countdown_timer),
            _bool_ru(tl.has_yield_pedestrian_sign),
            _bool_ru(tl.has_led_contours),
            tl.cable_laying,
            tl.cable_condition,
            tl.backup_power,
            _bool_ru(tl.near_school),
            _bool_ru(tl.has_sound_signal),
            _bool_ru(tl.has_vibro_module),
            _bool_ru(tl.has_night_quiet_mode),
            tl.tvp_count,
            tl.notes or "",
            issue_text or "",
        ]
        for col, val in enumerate(vals, start=1):
            cell = ws.cell(row=row_idx, column=col, value=val)
            _style_cell(cell, is_issue=(col == len(vals) and bool(issue_text)))

    _autofit(ws, len(TRAFFIC_LIGHT_COLUMNS))


async def generate_crosswalks_xlsx(
    crosswalks: list[Any],
    road_names: dict[uuid.UUID, str] | None = None,
) -> bytes:
    if road_names is None:
        road_ids = [cw.road_id for cw in crosswalks if cw.road_id is not None]
        road_names = await _fetch_road_names(road_ids)
    wb = Workbook()
    ws = wb.active
    ws.title = "Пешеходные переходы"
    build_crosswalks_sheet(ws, crosswalks, road_names)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


async def generate_traffic_lights_xlsx(
    traffic_lights: list[Any],
    road_names: dict[uuid.UUID, str] | None = None,
) -> bytes:
    if road_names is None:
        road_ids = [
            rid
            for tl in traffic_lights
            for rid in (tl.road_id, tl.secondary_road_id)
            if rid is not None
        ]
        road_names = await _fetch_road_names(road_ids)
    wb = Workbook()
    ws = wb.active
    ws.title = "Светофорные объекты"
    build_traffic_lights_sheet(ws, traffic_lights, road_names)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
