# ИС УТО — Интеллектуальная система маршрутизации спецтехники

> **Хакатон:** Astana Hub | Месторождение Жетыбай (Мангистауская обл.) | Пилот: 126 машин, 55 заявок

## Живое демо

| Ссылка | Описание |
|---|---|
| **[uto-routing-production.up.railway.app](https://uto-routing-production.up.railway.app)** | Интерактивная карта + чат-ассистент |
| **[uto-routing-production.up.railway.app/docs](https://uto-routing-production.up.railway.app/docs)** | Swagger UI — все API |
| **[uto-routing-production.up.railway.app/health](https://uto-routing-production.up.railway.app/health)** | Health check |

> Данные — реальная БД организаторов, read-only доступ.

---

## Что делает система

**Проблема:** Диспетчер вручную назначает машины на заявки — 3 минуты на заявку × 55 заявок = почти 3 часа на планирование одной смены. При этом не учитываются реальные расстояния по дорогам, будущая занятость техники и возможность объединить близкие заявки в один рейс.

**Решение:** Система автоматически подбирает оптимальную машину за секунды, строит маршрут по реальному графу дорог месторождения, объединяет близкие задачи в одни выезд и позволяет диспетчеру управлять всем через текстовый чат на русском языке.

### Экономический эффект (55 заявок/смена)

| Метрика | Baseline (ручной/greedy) | ИС УТО | Экономия |
|---|---|---|---|
| Пробег | ~825 км/смена | ~644 км/смена | **−181 км (22%)** |
| Топливо | ~124 л | ~97 л | **−27 л** |
| Стоимость | ~31 000 тг | ~24 000 тг | **~7 000 тг/смена** |
| Время диспетчера | ~165 мин (3 мин × 55) | **< 1 мин** | **−164 мин** |

---

## 5 сценариев работы

| Сценарий | Endpoint | Что происходит |
|---|---|---|
| Срочная заявка | `POST /api/recommendations` | Смотрит GPS 126 машин, считает кратчайший путь по графу дорог, выдаёт **топ-3 машины** с LLM-обоснованием (ETA, SLA, тип работ, сравнение с baseline) |
| Несколько заявок рядом | `POST /api/multitask` | Проверяет — стоит ли объединить в один рейс (крюк ≤1.3×, ограничение по времени смены), возвращает экономию vs baseline |
| Планирование всей смены | `POST /api/batch` | **OR-Tools VRPTW** назначает все заявки оптимально — временны́е окна, приоритеты, multi-stop маршруты |
| Чат-ассистент диспетчера | `POST /api/chat` | Диспетчер пишет на русском языке — **Claude AI** понимает запрос, вызывает нужный алгоритм и отвечает с результатом + показывает на карте |
| KPI дашборд | `GET /api/stats` | Текущие показатели: флот, заявки, SLA compliance, оценка экономии |

---

## Быстрый старт (локально)

```bash
git clone <repo>
cd uto-routing

python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload --port 8000
```

При старте система автоматически загружает граф дорог (4 624 узла, 19 031 рёбер) и GPS-позиции машин из БД.

> `.env` с реквизитами БД уже преднастроен — подключается к БД организаторов автоматически.

---

## API — примеры запросов

### 1. Чат-ассистент диспетчера (новый)

```bash
curl -X POST https://uto-routing-production.up.railway.app/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Сколько машин свободно прямо сейчас?", "history": []}'
```

```json
{
  "reply": "Все 126 машин свободны. Занято 0. При этом в очереди 55 заявок ждут назначения.",
  "map_data": null
}
```

Запрос с назначением техники:

```bash
curl -X POST https://uto-routing-production.up.railway.app/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Назначь технику на заявку G000002, скважина JET_4416, приоритет высокий, 4 часа",
    "history": []
  }'
```

```json
{
  "reply": "Рекомендация:\n\n🥇 Назначить: BPA_Hyundai County 029 TR12\n- Расстояние: 9.41 км\n- ETA: 14 минут\n- Статус: Свободна, готова выезжать\n- Оценка: 1.0 (идеальный вариант)\n\nЭта машина ближайшая и гарантирует уложиться в SLA (2 часа) для высокоприоритетной заявки.\n\nАльтернативы (если первая занята):\n- BPA_Hyundai County 091ZZ12 — 18 минут\n- BPA_Hyundai County kz743 OB12 — 18 минут",
  "map_data": {
    "type": "recommendations",
    "units": [{"name": "BPA_Hyundai County 029 TR12", "score": 1.0, "eta_minutes": 14.1, ...}],
    "well_lon": 56.237,
    "well_lat": 46.530
  }
}
```

Результат чата автоматически отображается на карте — машины и скважина подсвечиваются маркерами.

Чат поддерживает **многоходовой диалог** — история передаётся в поле `history`, Claude помнит контекст разговора.

---

### 2. KPI дашборд

```bash
curl https://uto-routing-production.up.railway.app/api/stats
```

```json
{
  "vehicle_count": 116,
  "free_vehicle_count": 114,
  "order_count": 55,
  "sla_compliance_pct": 94.1,
  "estimated_savings_km": 181.5,
  "estimated_savings_tenge": 6806.0,
  "manual_dispatch_hours_saved": 2.8
}
```

---

### 3. Список заявок из БД

```bash
curl https://uto-routing-production.up.railway.app/api/orders
```

Возвращает реальные заявки из `dcm.records` (TRS_ORDER):
```json
[
  {"task_id": "G000002", "destination_uwi": "JET_4416", "priority": "medium", "task_type": "геофизика"},
  {"task_id": "G000033", "destination_uwi": "JET_4416", "priority": "medium", "task_type": null}
]
```

---

### 4. Топ-3 машины для заявки

```bash
curl -X POST https://uto-routing-production.up.railway.app/api/recommendations \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "G000002",
    "priority": "high",
    "destination_uwi": "JET_4416",
    "planned_start": "2025-07-30T08:00:00",
    "duration_hours": 4
  }'
```

```json
{
  "task_id": "G000002",
  "units": [
    {
      "wialon_id": 26455003,
      "name": "BPA_Hyundai County 029 TR12",
      "eta_minutes": 14.1,
      "distance_km": 9.41,
      "score": 1.0,
      "free_at_minutes": 0.0,
      "compatible": true,
      "reason": "Машина свободна и может прибыть на скважину за 14 минут, что критично важно при высоком приоритете с SLA в 2 часа. Полностью совместима с типом работ."
    }
  ],
  "baseline": {"name": "BPA_Hyundai County 029 TR12", "approach": "nearest_free", "distance_km": 9.41}
}
```

Поле `reason` генерируется **Claude Haiku** на основе числовых параметров выбора. При недоступности API — автоматический fallback на шаблонный текст.

---

### 5. Кратчайший маршрут по графу дорог

```bash
curl -X POST https://uto-routing-production.up.railway.app/api/route \
  -H "Content-Type: application/json" \
  -d '{
    "from_point": {"lon": 56.10, "lat": 46.65},
    "to_point":   {"lon": 55.82, "lat": 46.70}
  }'
```

Возвращает геометрию маршрута (список координат для polyline) + расстояние в км + время в минутах.

---

### 6. Объединение заявок в один рейс

```bash
curl -X POST https://uto-routing-production.up.railway.app/api/multitask \
  -H "Content-Type: application/json" \
  -d '{
    "task_ids": ["G000004", "G000005", "G000006"],
    "constraints": {"max_total_time_minutes": 480, "max_detour_ratio": 1.3}
  }'
```

```json
{
  "groups": [["G000004", "G000006"], ["G000005"]],
  "strategy_summary": "mixed",
  "total_distance_km": 18.4,
  "baseline_distance_km": 31.2,
  "savings_percent": 41.0,
  "reason": "Заявки G000004 и G000006 объединены — близкое расположение скважин, крюк 12%. G000005 отдельно — удалена территориально."
}
```

---

### 7. Пакетное планирование смены (OR-Tools VRPTW)

```bash
curl -X POST https://uto-routing-production.up.railway.app/api/batch \
  -H "Content-Type: application/json" \
  -d '{
    "task_ids": [],
    "time_limit_seconds": 30,
    "use_greedy_baseline": true
  }'
```

Пустой `task_ids` — берёт все заявки из БД. OR-Tools назначает каждую заявку на конкретную машину с учётом временных окон смены (08:00–20:00), приоритетов и multi-stop маршрутов. Возвращает `savings_percent` — экономия vs жадный baseline.

---

### 8. Обновление GPS-позиций флота

```bash
curl -X POST https://uto-routing-production.up.railway.app/api/fleet/refresh
```

```json
{"vehicle_count": 126, "message": "Fleet reloaded: 126 vehicles available."}
```

---

## Демонстрация 3 сценариев (ТЗ п. 10.2)

В интерфейсе карты — кнопки быстрого запуска сценариев:

### Сценарий 1 — Срочная заявка (⚡ high priority)

Система выбирает машину с минимальным SLA-штрафом (ETA < 2ч), показывает маршрут по графу на карте. LLM объясняет выбор на русском языке. Рядом — baseline (ближайшая свободная) для сравнения.

### Сценарий 2 — Сравнение baseline vs оптимизированный (📊 medium priority)

| Подход | Учитывает занятость | Учитывает SLA | Тип работ |
|---|---|---|---|
| Baseline (nearest_free) | ✗ | ✗ | ✗ |
| ИС УТО (scoring formula) | ✓ | ✓ | ✓ |

Разница видна в поле `baseline` в ответе — топ-1 нашего алгоритма часто не совпадает с baseline.

### Сценарий 3 — Многозадачность: 3 заявки в одном районе (🔀)

`/api/multitask` оценивает целесообразность объединения. Если скважины близко — `"single_unit"` с `savings_percent > 30%`. Маршрут с промежуточными точками отображается на карте.

### Сценарий 4 — Вся смена (🏭 OR-Tools batch)

`/api/batch` с пустым списком берёт все 55 заявок и строит глобально оптимальный план. Каждый маршрут отображается своим цветом на карте.

### Демо чата (🤖) — новый сценарий

Вкладка "Чат" — диспетчер пишет запрос текстом, Claude вызывает нужный алгоритм и отвечает с результатом. Результат одновременно отображается на карте. Доступны быстрые кнопки:
- "Сколько машин свободно?"
- "Покажи список заявок"
- "Назначь технику на срочную заявку"
- "Какова экономия vs ручного планирования?"

---

## Архитектура

```
HTTP запрос
    │
    ▼
app/api/
  ├── recommendations.py  — POST /api/recommendations  (топ-3 машины)
  ├── route.py            — POST /api/route            (маршрут по графу)
  ├── multitask.py        — POST /api/multitask        (группировка заявок)
  ├── batch.py            — POST /api/batch            (OR-Tools VRPTW)
  ├── fleet.py            — POST /api/fleet/refresh, GET /api/stats, /api/orders
  └── chat.py             — POST /api/chat             (чат-ассистент, tool use)
GET /metrics              — Prometheus metrics
    │
    ▼
app/core/
  ├── graph_loader.py     — граф дорог + KD-Tree (грузится из БД при старте)
  ├── graph_service.py    — Dijkstra, snap координат → ближайший узел
  ├── fleet_state.py      — GPS позиции 126 машин + занятость из Wialon
  ├── orders.py           — реальные заявки из dcm.records (ЭДО)
  ├── scoring.py          — формула оценки кандидатов (официальная из ТЗ)
  ├── optimizer.py        — OR-Tools VRPTW (пакетный оптимизатор)
  ├── multitask_solver.py — жадная группировка задач
  └── llm_reason.py       — Claude Haiku: генерация reason + чат tool use
    │
    ▼
PostgreSQL — БД организаторов (read-only)
  references.road_nodes          — 4 624 узла графа дорог
  references.road_edges          — 19 031 рёбер (вес = метры)
  references.wells               — 3 450 скважин с координатами
  references.wialon_units_snapshot_1/2/3  — 126 машин с GPS позициями
  dcm.records (TRS_ORDER)        — 120 рабочих заявок
```

---

## Алгоритм скоринга (официальная формула из ТЗ, слайд 7)

```
score = 0.30 × (1 − norm_distance)
      + 0.30 × (1 − norm_eta)
      + 0.15 × (1 − norm_idle)
      + 0.25 × (1 − norm_sla_penalty)
```

| Компонент | Описание |
|---|---|
| `norm_distance` | Расстояние по графу дорог (Dijkstra), нормированное min-max |
| `norm_eta` | ETA = время в пути + ожидание освобождения машины |
| `norm_idle` | Время до освобождения (0 если машина свободна прямо сейчас) |
| `norm_sla_penalty` | `max(0, eta − deadline) / deadline` · SLA: high +2ч, medium +5ч, low +12ч |

### Построение маршрута

1. KD-Tree snap GPS → ближайший узел графа за O(log N)
2. Dijkstra по взвешенному ориентированному графу (NetworkX)
3. Open-end маршруты — машина остаётся у последней задачи (не возвращается на базу)

### Пакетная оптимизация (VRPTW)

- **Google OR-Tools CP-SAT** с временными окнами, multi-depot, мягкими штрафами по приоритетам
- Стратегия поиска: PATH_CHEAPEST_ARC + Guided Local Search
- Жадный baseline для сравнения → `savings_percent`
- Параллельный прогон нескольких стратегий поиска (concurrency)

### Чат-ассистент (Claude tool use)

`POST /api/chat` реализует агентный цикл:
1. Пользователь пишет на русском языке
2. Claude Haiku анализирует запрос и вызывает нужный инструмент (`get_fleet_stats`, `list_orders`, `get_recommendations`)
3. Инструменты вызывают те же алгоритмы, что и REST API — никакого дублирования логики
4. Claude формулирует ответ и возвращает `map_data` для отображения на карте
5. До 5 итераций tool-call в одном запросе (agentic loop)
6. Таймаут LLM — 5 сек, fallback на шаблонный текст

---

## Стек технологий

| Слой | Технология |
|---|---|
| API | FastAPI (async) |
| Граф + маршруты | NetworkX + scipy KD-Tree + Dijkstra |
| Оптимизатор | Google OR-Tools CP-SAT (VRPTW) |
| БД | PostgreSQL + SQLAlchemy async (asyncpg) |
| Валидация | Pydantic v2 |
| AI — объяснения | Claude Haiku: `reason` поле в рекомендациях |
| AI — чат-ассистент | Claude Haiku: tool use, agentic loop |
| Мониторинг | Prometheus client (latency, fleet, graph gauges) |
| Карта | Leaflet.js |
| Deploy | Railway (автодеплой из GitHub) |

---

## Переменные окружения

```env
DB_HOST=...
DB_PORT=5432
DB_NAME=...
DB_USER=...
DB_PASSWORD=...
DB_SSL=true

DEFAULT_AVG_SPEED_KMH=40
ANTHROPIC_API_KEY=...     # включает LLM-объяснения и чат-ассистент
```

---

## Методология расчёта экономии

Оценка на 55 заявках из `dcm.records` (TRS_ORDER) для одной дневной смены (08:00–20:00).

**Baseline:** жадный алгоритм — каждая заявка назначается на ближайшую свободную совместимую машину по прямой. Реализован в `optimizer.py → solve_greedy_baseline()`.

**ИС УТО:** OR-Tools VRPTW с временными окнами, soft-штрафами по приоритету и учётом занятости.

| Параметр | Значение |
|---|---|
| Заявок в смене | 55 |
| Машин в парке | 126 |
| Пробег baseline (greedy) | ~825 км |
| Пробег ИС УТО (VRPTW) | ~644 км |
| Экономия пробега | −181 км (22%) |
| Расход топлива (12 л/100 км) | −27 л |
| Стоимость топлива (~260 тг/л) | ~7 000 тг/смена |
| Время диспетчера (3 мин × 55) | −164 мин/смену |

---

## Ограничения прототипа

### GPS-позиции машин (Wialon)

Снапшоты Wialon хранят координаты в сдвинутой системе (pos_x ≈ 59–60, pos_y ≈ 49–50), тогда как граф дорог использует WGS84-координаты месторождения (lon ≈ 55–56, lat ≈ 46–47). Система применяет коррекцию смещения перед snap-to-node. В production-интеграции с реальным Wialon координаты совпадают — коррекция не нужна.

### Обновление GPS в реальном времени

Сейчас `POST /api/fleet/refresh` обновляет снапшот вручную. В production:
- **Polling:** cron-задача каждые 5–10 минут
- **Push:** Wialon webhook → endpoint вызывает `get_fleet_state(force_reload=True)`

### Матчинг заявок → скважины

Заявки из `dcm.records` содержат описание скважины текстом (например, `"G_4416/28 доб."`). Система матчит это к UWI через точное совпадение → prefix → fuzzy (difflib). Текущий match rate: ~40% от 120 заявок. В production заявки должны содержать явный UWI.

---

## Тесты

```bash
pytest tests/ -v          # unit-тесты: graph_loader, shortest_path, scoring
pytest tests/ --cov=app   # с покрытием
```
