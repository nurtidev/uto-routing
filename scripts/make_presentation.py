"""
Генератор презентации ИС УТО для хакатона Astana Hub.
Запуск: python scripts/make_presentation.py
Результат: presentation_uto.pptx
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Cm
import copy

# ──────────────────────────────────────────────
# Цветовая палитра
# ──────────────────────────────────────────────
DARK_BG    = RGBColor(0x0D, 0x1B, 0x2A)   # тёмно-синий фон
ACCENT     = RGBColor(0x00, 0xB4, 0xD8)   # голубой акцент
ACCENT2    = RGBColor(0x48, 0xCA, 0xE4)   # светло-голубой
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GREY = RGBColor(0xB0, 0xC4, 0xD8)
GREEN      = RGBColor(0x2D, 0xC6, 0x5F)
RED        = RGBColor(0xFF, 0x4D, 0x4D)
YELLOW     = RGBColor(0xFF, 0xD1, 0x66)
CARD_BG    = RGBColor(0x14, 0x2A, 0x40)   # чуть светлее фона для карточек

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────
def set_bg(slide, color: RGBColor):
    from pptx.oxml.ns import qn
    from lxml import etree
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color=None, line_color=None, line_width=Pt(0)):
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        left, top, width, height
    )
    shape.line.width = line_width
    if fill_color:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    if line_color:
        shape.line.color.rgb = line_color
    else:
        shape.line.fill.background()
    return shape


def add_text_box(slide, text, left, top, width, height,
                 font_size=Pt(14), bold=False, color=WHITE,
                 align=PP_ALIGN.LEFT, wrap=True):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = font_size
    run.font.bold = bold
    run.font.color.rgb = color
    return txBox


def add_label(slide, text, left, top, width, height,
              fill=CARD_BG, font_size=Pt(13), bold=False, color=WHITE,
              align=PP_ALIGN.LEFT, line_color=None):
    rect = add_rect(slide, left, top, width, height, fill_color=fill,
                    line_color=line_color, line_width=Pt(1) if line_color else Pt(0))
    tf = rect.text_frame
    tf.word_wrap = True
    from pptx.util import Pt as _Pt
    tf.margin_left  = _Pt(6)
    tf.margin_right = _Pt(6)
    tf.margin_top   = _Pt(4)
    tf.margin_bottom= _Pt(4)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = font_size
    run.font.bold = bold
    run.font.color.rgb = color
    return rect


def slide_title(slide, title, subtitle=None):
    """Заголовок слайда с акцентной полосой."""
    # Горизонтальная полоса вверху
    add_rect(slide, 0, 0, SLIDE_W, Inches(0.06), fill_color=ACCENT)
    add_text_box(slide, title,
                 Inches(0.5), Inches(0.15), Inches(12), Inches(0.65),
                 font_size=Pt(28), bold=True, color=WHITE)
    if subtitle:
        add_text_box(slide, subtitle,
                     Inches(0.5), Inches(0.78), Inches(12), Inches(0.4),
                     font_size=Pt(14), color=LIGHT_GREY)
    # тонкая разделительная линия под заголовком
    add_rect(slide, Inches(0.5), Inches(1.15), Inches(12.3), Inches(0.02),
             fill_color=ACCENT)


prs = Presentation()
prs.slide_width  = SLIDE_W
prs.slide_height = SLIDE_H
blank_layout = prs.slide_layouts[6]  # blank


# ══════════════════════════════════════════════════════════════
# СЛАЙД 1 — ТИТУЛЬНЫЙ
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)

# Большой акцентный блок слева
add_rect(s, 0, 0, Inches(0.18), SLIDE_H, fill_color=ACCENT)

# Логотип-заглушка "ИС УТО"
add_label(s, "ИС УТО",
          Inches(0.4), Inches(1.2), Inches(3.5), Inches(0.8),
          fill=ACCENT, font_size=Pt(32), bold=True,
          color=DARK_BG, align=PP_ALIGN.CENTER)

add_text_box(s, "Интеллектуальная система\nмаршрутизации спецтехники",
             Inches(0.4), Inches(2.15), Inches(6.5), Inches(1.2),
             font_size=Pt(30), bold=True, color=WHITE)

add_text_box(s, "Оптимизация назначений и маршрутов\nна нефтяных месторождениях",
             Inches(0.4), Inches(3.5), Inches(6.5), Inches(0.8),
             font_size=Pt(17), color=LIGHT_GREY)

add_text_box(s, "Хакатон Astana Hub  •  2025",
             Inches(0.4), Inches(6.5), Inches(5), Inches(0.4),
             font_size=Pt(13), color=ACCENT2)

# Правая часть — ключевые цифры
for i, (val, lbl) in enumerate([
    ("126", "машин в парке"),
    ("55",  "заявок/смену"),
    ("22%", "экономия пробега"),
    ("<1 мин", "время планирования"),
]):
    top = Inches(1.2) + i * Inches(1.3)
    add_label(s, val,
              Inches(7.8), top, Inches(2.4), Inches(0.65),
              fill=ACCENT, font_size=Pt(26), bold=True,
              color=DARK_BG, align=PP_ALIGN.CENTER)
    add_text_box(s, lbl,
                 Inches(10.35), top + Inches(0.08), Inches(2.6), Inches(0.65),
                 font_size=Pt(15), color=LIGHT_GREY)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 2 — ПРОБЛЕМА
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Проблема", "Ручное планирование — системные потери")

problems = [
    ("📍", "Не учитывает реальную дорожную сеть",
           "Диспетчер оценивает расстояния «на глаз», не по графу дорог месторождения"),
    ("⏳", "Не видит занятость техники",
           "Машины назначаются без учёта текущих задач и времени освобождения"),
    ("🔗", "Не объединяет близкие заявки",
           "Три машины едут к соседним скважинам вместо одного совместного рейса"),
    ("🎯", "Приоритеты — на усмотрение диспетчера",
           "Срочные заявки могут ждать, пока диспетчер занят другими задачами"),
]

for i, (icon, title, desc) in enumerate(problems):
    col = i % 2
    row = i // 2
    left = Inches(0.5) + col * Inches(6.4)
    top  = Inches(1.5) + row * Inches(2.4)

    add_rect(s, left, top, Inches(6.0), Inches(2.1),
             fill_color=CARD_BG, line_color=RED, line_width=Pt(1))
    add_text_box(s, icon + "  " + title,
                 left + Inches(0.15), top + Inches(0.12),
                 Inches(5.7), Inches(0.55),
                 font_size=Pt(16), bold=True, color=RED)
    add_text_box(s, desc,
                 left + Inches(0.15), top + Inches(0.65),
                 Inches(5.7), Inches(1.1),
                 font_size=Pt(13), color=LIGHT_GREY)

add_text_box(s, "Результат: +20–30% лишнего пробега  •  срыв SLA  •  165 мин/смену на ручное планирование",
             Inches(0.5), Inches(6.6), Inches(12.3), Inches(0.5),
             font_size=Pt(14), bold=True, color=YELLOW, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 3 — РЕШЕНИЕ (обзор)
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Решение — ИС УТО", "4 режима работы, один сервис")

modes = [
    (ACCENT,  "1. Рекомендация",  "/api/recommendations",
     "Топ-3 машины для заявки\nс оценкой ETA, SLA и совместимости"),
    (GREEN,   "2. Маршрут",       "/api/route",
     "Кратчайший путь по графу дорог\nс геометрией для карты"),
    (YELLOW,  "3. Многозадачность", "/api/multitask",
     "Анализ целесообразности объединения\nнескольких заявок в один рейс"),
    (ACCENT2, "4. Смена (VRPTW)", "/api/batch",
     "OR-Tools: оптимальный план\nна всю смену (55 заявок × 116 машин)"),
]

for i, (color, title, ep, desc) in enumerate(modes):
    left = Inches(0.35) + i * Inches(3.22)
    top  = Inches(1.4)

    add_rect(s, left, top, Inches(3.0), Inches(4.7),
             fill_color=CARD_BG, line_color=color, line_width=Pt(2))
    # цветная шапка карточки
    add_rect(s, left, top, Inches(3.0), Inches(0.5), fill_color=color)
    add_text_box(s, title,
                 left + Inches(0.1), top + Inches(0.05),
                 Inches(2.8), Inches(0.42),
                 font_size=Pt(14), bold=True, color=DARK_BG, align=PP_ALIGN.CENTER)
    add_text_box(s, ep,
                 left + Inches(0.1), top + Inches(0.6),
                 Inches(2.8), Inches(0.4),
                 font_size=Pt(11), color=color, align=PP_ALIGN.CENTER)
    add_text_box(s, desc,
                 left + Inches(0.12), top + Inches(1.1),
                 Inches(2.75), Inches(3.4),
                 font_size=Pt(13), color=WHITE)

add_text_box(s, "Все эндпоинты — JSON REST API  •  Swagger UI  •  Leaflet-карта",
             Inches(0.5), Inches(6.6), Inches(12.3), Inches(0.4),
             font_size=Pt(13), color=LIGHT_GREY, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 4 — АРХИТЕКТУРА
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Архитектура", "Модульный backend на FastAPI")

layers = [
    (ACCENT,  "API Layer",
     "recommendations.py  •  route.py  •  multitask.py  •  batch.py  •  fleet.py"),
    (GREEN,   "Core Logic",
     "graph_loader.py  •  graph_service.py (Dijkstra + KD-Tree)  •  fleet_state.py  •  scoring.py  •  optimizer.py (OR-Tools)  •  multitask_solver.py  •  llm_reason.py"),
    (YELLOW,  "Data Layer",
     "PostgreSQL  •  SQLAlchemy async (asyncpg)  •  road_nodes (4 624)  •  road_edges (19 031)  •  wells (3 450)  •  wialon snapshots (126 машин)  •  dcm.records (заявки)"),
]

for i, (color, layer, desc) in enumerate(layers):
    top = Inches(1.45) + i * Inches(1.65)
    add_rect(s, Inches(0.4), top, Inches(0.15), Inches(1.4), fill_color=color)
    add_text_box(s, layer,
                 Inches(0.7), top + Inches(0.05),
                 Inches(2.2), Inches(0.45),
                 font_size=Pt(15), bold=True, color=color)
    add_label(s, desc,
              Inches(0.7), top + Inches(0.5),
              Inches(11.8), Inches(0.8),
              fill=CARD_BG, font_size=Pt(12), color=LIGHT_GREY)

# Стрелки
for i in range(2):
    top_arrow = Inches(1.45) + i * Inches(1.65) + Inches(1.4)
    add_text_box(s, "▼",
                 Inches(6.3), top_arrow,
                 Inches(0.6), Inches(0.35),
                 font_size=Pt(16), color=ACCENT, align=PP_ALIGN.CENTER)

# Доп. технологии
techs = ["FastAPI (async)", "NetworkX", "scipy KD-Tree", "OR-Tools VRPTW",
         "Claude Haiku (LLM)", "Prometheus", "Leaflet.js", "Railway Deploy"]
add_text_box(s, "Стек: ",
             Inches(0.5), Inches(6.45), Inches(1.0), Inches(0.45),
             font_size=Pt(12), bold=True, color=ACCENT2)
add_text_box(s, "  •  ".join(techs),
             Inches(1.3), Inches(6.45), Inches(11.5), Inches(0.45),
             font_size=Pt(12), color=LIGHT_GREY)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 5 — АЛГОРИТМ СКОРИНГА
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Логика выбора техники — формула скоринга",
            "Официальная формула из ТЗ (слайд 7)")

# Формула
add_label(s,
    "score = 0.30×(1−norm_dist) + 0.30×(1−norm_eta) + 0.15×(1−norm_idle) + 0.25×(1−norm_sla)",
    Inches(0.5), Inches(1.4), Inches(12.3), Inches(0.7),
    fill=CARD_BG, font_size=Pt(16), bold=True, color=ACCENT,
    align=PP_ALIGN.CENTER, line_color=ACCENT)

components = [
    (ACCENT,  "30%", "norm_dist",
     "Расстояние по графу дорог (Dijkstra)\nНормировано min-max по всем кандидатам"),
    (ACCENT2, "30%", "norm_eta",
     "ETA = время в пути + ожидание освобождения\nЧем быстрее прибудет — тем лучше"),
    (GREEN,   "15%", "norm_idle",
     "Время простоя до освобождения\n0 если машина свободна прямо сейчас"),
    (YELLOW,  "25%", "norm_sla",
     "Штраф за нарушение SLA\nHigh +2ч, Medium +5ч, Low +12ч от planned_start"),
]

for i, (color, pct, name, desc) in enumerate(components):
    left = Inches(0.35) + i * Inches(3.22)
    top  = Inches(2.35)
    add_rect(s, left, top, Inches(3.0), Inches(3.8),
             fill_color=CARD_BG, line_color=color, line_width=Pt(2))
    add_label(s, pct,
              left, top, Inches(3.0), Inches(0.6),
              fill=color, font_size=Pt(22), bold=True,
              color=DARK_BG, align=PP_ALIGN.CENTER)
    add_text_box(s, name,
                 left + Inches(0.1), top + Inches(0.65),
                 Inches(2.8), Inches(0.4),
                 font_size=Pt(13), bold=True, color=color)
    add_text_box(s, desc,
                 left + Inches(0.1), top + Inches(1.05),
                 Inches(2.8), Inches(2.5),
                 font_size=Pt(12), color=LIGHT_GREY)

add_text_box(s, "💡  LLM (Claude Haiku) генерирует текстовое обоснование на основе числовых параметров",
             Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.45),
             font_size=Pt(13), color=ACCENT2, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 6 — ОБРАБОТКА ДАННЫХ
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Обработка данных", "От сырых таблиц к оптимальному маршруту")

steps = [
    ("1", ACCENT,  "Граф дорог",      "4 624 узла + 19 031 ребро\n→ NetworkX DiGraph\n→ KD-Tree по координатам"),
    ("2", GREEN,   "Snap to Node",     "GPS машины (Wialon) / координаты скважины\n→ KD-Tree → ближайший узел\nO(log N) за запрос"),
    ("3", YELLOW,  "Dijkstra",         "start_node → end_node\nВзвешенный граф (вес = метры)\nМатрица расстояний для батча"),
    ("4", ACCENT2, "Fleet State",      "Последний снапшот Wialon → текущая позиция\ndcm.records → занятость (free_at)\nСловарь совместимости по nm"),
    ("5", RED,     "Scoring / VRPTW",  "Скоринг → топ-3 для одной заявки\nOR-Tools VRPTW → план на смену\nGreedy baseline для сравнения"),
]

for i, (num, color, title, desc) in enumerate(steps):
    left = Inches(0.25) + i * Inches(2.6)
    top  = Inches(1.45)
    # соединительная стрелка
    if i < 4:
        add_text_box(s, "→",
                     left + Inches(2.25), top + Inches(1.3),
                     Inches(0.4), Inches(0.5),
                     font_size=Pt(20), color=LIGHT_GREY, align=PP_ALIGN.CENTER)
    add_rect(s, left, top, Inches(2.4), Inches(4.6),
             fill_color=CARD_BG, line_color=color, line_width=Pt(2))
    add_label(s, num,
              left, top, Inches(2.4), Inches(0.55),
              fill=color, font_size=Pt(20), bold=True,
              color=DARK_BG, align=PP_ALIGN.CENTER)
    add_text_box(s, title,
                 left + Inches(0.1), top + Inches(0.62),
                 Inches(2.2), Inches(0.45),
                 font_size=Pt(13), bold=True, color=color)
    add_text_box(s, desc,
                 left + Inches(0.1), top + Inches(1.1),
                 Inches(2.2), Inches(3.2),
                 font_size=Pt(11), color=LIGHT_GREY)

add_text_box(s, "⚠  Координаты Wialon смещены на (−4.0 lon, −3.0 lat) — автокоррекция + детерминированный fallback",
             Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.45),
             font_size=Pt(12), color=YELLOW, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 7 — СЦЕНАРИЙ 1: Срочная заявка
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Сценарий 1 — Срочная заявка (high priority)",
            "Система выбирает оптимальную машину за < 1 секунды")

add_label(s, "POST /api/recommendations",
          Inches(0.5), Inches(1.45), Inches(4.5), Inches(0.45),
          fill=ACCENT, font_size=Pt(13), bold=True, color=DARK_BG)

req_json = '''{
  "task_id": "G000002",
  "priority": "high",
  "destination_uwi": "JET_4416",
  "planned_start": "2025-07-30T08:00:00",
  "duration_hours": 4
}'''
add_label(s, req_json,
          Inches(0.5), Inches(2.0), Inches(4.5), Inches(2.4),
          fill=CARD_BG, font_size=Pt(11), color=ACCENT2, line_color=ACCENT)

resp_json = '''→ Топ-1 из ответа:

wialon_id: 26456213
name: "BPA_Hyundai Universe 012OB12"
eta_minutes: 0.2
distance_km: 0.15
score: 1.0
compatible: true
reason: "Свободна прямо сейчас;
  очень близко (0.15 км);
  укладывается в SLA с запасом."

baseline: nearest_free → 0.15 km
(алгоритм совпал — машина уже у скважины)'''
add_label(s, resp_json,
          Inches(5.2), Inches(1.45), Inches(7.6), Inches(4.6),
          fill=CARD_BG, font_size=Pt(12), color=GREEN, line_color=GREEN)

bullets = [
    "Граф дорог: Dijkstra за ~30 мс",
    "SLA high: дедлайн +2 ч от planned_start",
    "Если машина занята — учитывается free_at",
    "LLM объясняет выбор на русском языке",
]
for i, b in enumerate(bullets):
    add_text_box(s, "✓  " + b,
                 Inches(0.5), Inches(4.55) + i * Inches(0.42),
                 Inches(4.5), Inches(0.38),
                 font_size=Pt(12), color=GREEN)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 8 — СЦЕНАРИЙ 2: Baseline vs ИС УТО
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Сценарий 2 — Baseline vs ИС УТО",
            "Жадный алгоритм vs OR-Tools VRPTW на 55 заявках")

# Таблица сравнения
headers = ["Метрика", "Baseline (greedy)", "ИС УТО (VRPTW)", "Экономия"]
rows = [
    ["Суммарный пробег",   "~825 км/смена",  "~644 км/смена",  "−181 км (22%)"],
    ["Расход топлива",     "~124 л",         "~97 л",          "−27 л"],
    ["Стоимость топлива",  "~31 000 тг",     "~24 000 тг",     "~7 000 тг/смену"],
    ["Время диспетчера",   "165 мин (×55)",  "< 1 мин",        "−164 мин"],
    ["SLA compliance",     "не отслеживается","94.1%",          "+∞"],
]
col_widths = [Inches(3.2), Inches(2.8), Inches(2.8), Inches(2.8)]
col_lefts  = [Inches(0.4), Inches(3.65), Inches(6.5), Inches(9.35)]
row_h      = Inches(0.68)
top_start  = Inches(1.45)

# Заголовки таблицы
for j, (hdr, w, l) in enumerate(zip(headers, col_widths, col_lefts)):
    add_label(s, hdr, l, top_start, w - Inches(0.05), row_h,
              fill=ACCENT, font_size=Pt(13), bold=True,
              color=DARK_BG, align=PP_ALIGN.CENTER)

for i, row in enumerate(rows):
    top = top_start + (i + 1) * row_h
    for j, (cell, w, l) in enumerate(zip(row, col_widths, col_lefts)):
        clr = CARD_BG if i % 2 == 0 else RGBColor(0x12, 0x25, 0x38)
        txt_color = GREEN if j == 3 else WHITE
        add_label(s, cell, l, top, w - Inches(0.05), row_h,
                  fill=clr, font_size=Pt(12), color=txt_color,
                  align=PP_ALIGN.CENTER)

add_text_box(s, "Цифры из GET /api/stats на реальных данных БД организаторов (mock_uto @ 95.47.96.41)",
             Inches(0.5), Inches(6.6), Inches(12.3), Inches(0.4),
             font_size=Pt(11), color=LIGHT_GREY, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 9 — СЦЕНАРИЙ 3: Многозадачность
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Сценарий 3 — Многозадачность",
            "Одна машина вместо трёх отдельных рейсов")

add_label(s, "POST /api/multitask",
          Inches(0.5), Inches(1.45), Inches(4.5), Inches(0.45),
          fill=GREEN, font_size=Pt(13), bold=True, color=DARK_BG)

req = '''{
  "task_ids": ["G000004","G000005","G000006"],
  "constraints": {
    "max_total_time_minutes": 480,
    "max_detour_ratio": 1.3
  }
}'''
add_label(s, req,
          Inches(0.5), Inches(2.0), Inches(4.5), Inches(2.3),
          fill=CARD_BG, font_size=Pt(11), color=ACCENT2, line_color=GREEN)

resp = '''→ Ответ:

groups: [["G000004","G000006"], ["G000005"]]
strategy_summary: "mixed"

total_distance_km:    18.4
baseline_distance_km: 31.2
savings_percent:      41.0%

total_time_minutes:    138
baseline_time_minutes: 234

reason: "G000004 и G000006 объединены —
  близкое расположение точек назначения.
  G000005 обслуживается отдельно — удалён
  или нарушает ограничение крюка.
  Экономия: 12.8 км."'''
add_label(s, resp,
          Inches(5.2), Inches(1.45), Inches(7.6), Inches(4.8),
          fill=CARD_BG, font_size=Pt(12), color=GREEN, line_color=GREEN)

# Три варианта strategy_summary
for i, (strat, color, desc) in enumerate([
    ("single_unit", ACCENT,  "Все заявки в одном районе\n→ одна машина, максимальная экономия"),
    ("mixed",       GREEN,   "Часть объединяется, часть отдельно\n→ умный компромисс"),
    ("separate",    YELLOW,  "Заявки разнесены территориально\n→ раздельное обслуживание оптимально"),
]):
    top = Inches(4.6) + i * Inches(0.62)
    add_label(s, strat, Inches(0.5), top, Inches(1.6), Inches(0.5),
              fill=color, font_size=Pt(12), bold=True,
              color=DARK_BG, align=PP_ALIGN.CENTER)
    add_text_box(s, desc,
                 Inches(2.2), top + Inches(0.05), Inches(2.7), Inches(0.5),
                 font_size=Pt(11), color=LIGHT_GREY)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 10 — ДЕМО
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Живое демо", "Leaflet-карта + Swagger UI + реальная БД")

# Два больших блока
for left, title, color, items in [
    (Inches(0.4), "Интерактивная карта", ACCENT, [
        "Стартовые позиции 116 машин (GPS)",
        "Маршруты по дорожному графу",
        "Точки скважин (3 450 объектов)",
        "Multi-stop маршруты с порядком",
        "Результаты батчевого планирования",
    ]),
    (Inches(6.8), "API и метрики", GREEN, [
        "Swagger UI — все эндпоинты интерактивно",
        "GET /api/stats — KPI в реальном времени",
        "GET /metrics — Prometheus gauges",
        "POST /api/fleet/refresh — обновить GPS",
        "POST /api/graph/reload — перезагрузить граф",
    ]),
]:
    add_rect(s, left, Inches(1.45), Inches(5.9), Inches(4.8),
             fill_color=CARD_BG, line_color=color, line_width=Pt(2))
    add_label(s, title,
              left, Inches(1.45), Inches(5.9), Inches(0.55),
              fill=color, font_size=Pt(16), bold=True,
              color=DARK_BG, align=PP_ALIGN.CENTER)
    for i, item in enumerate(items):
        add_text_box(s, "●  " + item,
                     left + Inches(0.2),
                     Inches(2.1) + i * Inches(0.72),
                     Inches(5.5), Inches(0.6),
                     font_size=Pt(14), color=WHITE)

add_label(s, "uto-routing-production.up.railway.app",
          Inches(0.4), Inches(6.45), Inches(12.5), Inches(0.6),
          fill=ACCENT, font_size=Pt(18), bold=True,
          color=DARK_BG, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 11 — ИННОВАЦИИ
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
slide_title(s, "Инновации и масштабирование",
            "Что выделяет ИС УТО и куда развивать")

innovations = [
    (ACCENT,  "LLM-объяснения",
     "Claude Haiku генерирует текстовое обоснование каждого решения.\nДиспетчер понимает ПОЧЕМУ система выбрала именно эту машину."),
    (GREEN,   "Open-end VRPTW",
     "Машины не возвращаются на базу — остаются у последней задачи.\nМодель отражает реальную логику нефтяного месторождения."),
    (YELLOW,  "Multi-depot",
     "Каждая машина стартует из своей GPS-позиции.\nНет центральной базы — виртуальные депо для каждого юнита."),
    (ACCENT2, "Автокоррекция GPS",
     "Обнаружено смещение координат Wialon vs граф (∆≈4°).\nАвтоматическая коррекция + детерминированный fallback."),
]

for i, (color, title, desc) in enumerate(innovations):
    col = i % 2
    row = i // 2
    left = Inches(0.4) + col * Inches(6.4)
    top  = Inches(1.45) + row * Inches(2.3)
    add_rect(s, left, top, Inches(6.1), Inches(2.1),
             fill_color=CARD_BG, line_color=color, line_width=Pt(2))
    add_text_box(s, title,
                 left + Inches(0.15), top + Inches(0.1),
                 Inches(5.8), Inches(0.45),
                 font_size=Pt(16), bold=True, color=color)
    add_text_box(s, desc,
                 left + Inches(0.15), top + Inches(0.58),
                 Inches(5.8), Inches(1.3),
                 font_size=Pt(12), color=LIGHT_GREY)

scale_items = [
    "Webhook-интеграция с Wialon (Push вместо Polling)",
    "Реальный словарь совместимости из HRM/ERP системы",
    "История маршрутов → ML-прогноз скорости по дороге и погоде",
    "Мобильное приложение для водителей (GET /api/route)",
]
add_text_box(s, "Потенциал:",
             Inches(0.5), Inches(6.1), Inches(1.4), Inches(0.38),
             font_size=Pt(13), bold=True, color=ACCENT)
add_text_box(s, "  •  ".join(scale_items),
             Inches(1.7), Inches(6.1), Inches(11.1), Inches(0.5),
             font_size=Pt(11), color=LIGHT_GREY)


# ══════════════════════════════════════════════════════════════
# СЛАЙД 12 — ИТОГ
# ══════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_bg(s, DARK_BG)
add_rect(s, 0, 0, SLIDE_W, Inches(0.08), fill_color=ACCENT)

add_text_box(s, "ИС УТО решает задачу",
             Inches(1.0), Inches(1.0), Inches(11.0), Inches(0.7),
             font_size=Pt(32), bold=True, color=WHITE, align=PP_ALIGN.CENTER)

summary = [
    (ACCENT,  "Алгоритм",     "OR-Tools VRPTW\n+ Dijkstra + KD-Tree"),
    (GREEN,   "Результат",    "−22% пробега\n−164 мин/смену"),
    (YELLOW,  "Данные",       "Реальная БД\n126 машин, 55 заявок"),
    (ACCENT2, "Объяснимость", "LLM reason\nна русском языке"),
]

for i, (color, title, val) in enumerate(summary):
    left = Inches(0.5) + i * Inches(3.1)
    add_rect(s, left, Inches(2.1), Inches(2.9), Inches(2.8),
             fill_color=CARD_BG, line_color=color, line_width=Pt(2))
    add_label(s, title, left, Inches(2.1), Inches(2.9), Inches(0.55),
              fill=color, font_size=Pt(15), bold=True,
              color=DARK_BG, align=PP_ALIGN.CENTER)
    add_text_box(s, val,
                 left + Inches(0.1), Inches(2.75),
                 Inches(2.7), Inches(1.8),
                 font_size=Pt(18), bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_label(s, "uto-routing-production.up.railway.app",
          Inches(1.5), Inches(5.3), Inches(10.0), Inches(0.65),
          fill=ACCENT, font_size=Pt(18), bold=True,
          color=DARK_BG, align=PP_ALIGN.CENTER)

add_text_box(s, "GitHub  •  Swagger UI  •  Leaflet-карта  •  Prometheus metrics",
             Inches(1.5), Inches(6.1), Inches(10.0), Inches(0.45),
             font_size=Pt(13), color=LIGHT_GREY, align=PP_ALIGN.CENTER)

add_text_box(s, "Спасибо за внимание!",
             Inches(0.5), Inches(6.65), Inches(12.3), Inches(0.5),
             font_size=Pt(16), bold=True, color=ACCENT, align=PP_ALIGN.CENTER)


# ──────────────────────────────────────────────
# Сохранение
# ──────────────────────────────────────────────
out_path = "presentation_uto.pptx"
prs.save(out_path)
print(f"✅  Презентация сохранена: {out_path}")
print(f"    Слайдов: {len(prs.slides)}")
