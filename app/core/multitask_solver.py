"""
Multi-stop task grouping solver.

Correct economic model (matches TZ section 7.4 example):
  - Baseline: each task served by its OWN vehicle → N separate trips
    Cost per trip ≈ avg distance from the field's vehicle cluster to that well
  - Combined: ONE vehicle visits all K wells in sequence (TSP tour)
    Cost = arrival_trip + inter-well tour

  Saving = sum(separate_trips) − combined_trip_cost

  For same-well tasks: trivially combine (0 extra distance, (K-1) trips saved).

Algorithm:
  1. Pre-group tasks at the same graph node (same well) — always beneficial.
  2. Greedy merge remaining single-well groups by best saving.
  3. Compute final savings vs baseline.
"""
from __future__ import annotations

import itertools
import math
from collections import defaultdict

from app.models.responses import MultitaskResponse


def solve_grouping(
    tasks: list[dict],
    dist_matrix: dict[tuple[int, int], float],
    max_detour_ratio: float,
    max_total_time_minutes: float,
) -> MultitaskResponse:
    from app.config import get_settings
    speed_kmh = get_settings().default_avg_speed_kmh

    task_ids = [t["task_id"] for t in tasks]
    node_map = {t["task_id"]: t.get("node") for t in tasks}
    all_task_nodes = [n for n in node_map.values() if n is not None]

    # Field-wide average inter-well distance — used as proxy for vehicle→well trip
    field_avg_m = _field_avg_dist(all_task_nodes, dist_matrix)

    # ── Step 1: pre-group tasks that share the same destination node ───
    node_bucket: dict[int | None, list[str]] = defaultdict(list)
    for tid in task_ids:
        node_bucket[node_map[tid]].append(tid)

    groups: list[list[str]] = []
    same_node_savings_m = 0.0
    for node, tids in node_bucket.items():
        groups.append(tids)
        if len(tids) > 1:
            # Each extra trip to the same well is fully eliminated
            same_node_savings_m += (len(tids) - 1) * field_avg_m

    # ── Step 2: greedy merge groups with different destination nodes ───
    improved = True
    while improved:
        improved = False
        best_saving_m = 0.0
        best_pair: tuple[int, int] | None = None

        for i, j in itertools.combinations(range(len(groups)), 2):
            g_i, g_j = groups[i], groups[j]
            merged = g_i + g_j

            cost_merged, time_merged = _trip_cost(
                merged, node_map, dist_matrix, speed_kmh, field_avg_m
            )
            cost_i, _ = _trip_cost(g_i, node_map, dist_matrix, speed_kmh, field_avg_m)
            cost_j, _ = _trip_cost(g_j, node_map, dist_matrix, speed_kmh, field_avg_m)
            cost_separate = cost_i + cost_j

            if cost_separate < 1.0:
                continue

            detour = cost_merged / cost_separate if cost_separate > 0 else math.inf
            saving = cost_separate - cost_merged

            if (
                detour <= max_detour_ratio
                and time_merged <= max_total_time_minutes
                and saving > best_saving_m
            ):
                best_saving_m = saving
                best_pair = (i, j)

        if best_pair:
            i, j = best_pair
            new_group = groups[i] + groups[j]
            for idx in sorted([i, j], reverse=True):
                groups.pop(idx)
            groups.append(new_group)
            improved = True

    # ── Step 3: compute total cost and baseline ────────────────────────
    baseline_m = sum(
        _trip_cost([tid], node_map, dist_matrix, speed_kmh, field_avg_m)[0]
        for tid in task_ids
    )
    baseline_m += same_node_savings_m   # add back same-node eliminated trips to baseline

    total_m = 0.0
    for g in groups:
        total_m += _trip_cost(g, node_map, dist_matrix, speed_kmh, field_avg_m)[0]

    total_time = sum(
        _trip_cost(g, node_map, dist_matrix, speed_kmh, field_avg_m)[1]
        for g in groups
    )

    savings_pct = 0.0
    if baseline_m > 1.0:
        savings_pct = max(0.0, (baseline_m - total_m) / baseline_m * 100)

    # ── Strategy label ─────────────────────────────────────────────────
    if len(groups) == 1:
        strategy = "single_unit"
    elif any(len(g) > 1 for g in groups):
        strategy = "mixed"
    else:
        strategy = "separate"

    reason = _build_reason(groups, node_map, dist_matrix, baseline_m / 1000, total_m / 1000)

    return MultitaskResponse(
        groups=groups,
        strategy_summary=strategy,
        total_distance_km=round(total_m / 1000, 2),
        total_time_minutes=round(total_time, 1),
        baseline_distance_km=round(baseline_m / 1000, 2),
        baseline_time_minutes=round(baseline_m / 1000 / speed_kmh * 60, 1),
        savings_percent=round(savings_pct, 1),
        reason=reason,
    )


# ── Helpers ────────────────────────────────────────────────────────────────────

def _get_dist(n1: int | None, n2: int | None, dm: dict) -> float:
    if n1 is None or n2 is None or n1 == n2:
        return 0.0
    return dm.get((n1, n2), dm.get((n2, n1), math.inf))


def _field_avg_dist(nodes: list[int], dm: dict) -> float:
    """Average pairwise graph distance across task nodes (metres). Fallback 15 km."""
    valid = [n for n in nodes if n is not None]
    if len(valid) < 2:
        return 15_000.0
    distances = [
        _get_dist(valid[i], valid[j], dm)
        for i in range(len(valid))
        for j in range(i + 1, len(valid))
    ]
    finite = [d for d in distances if not math.isinf(d) and d > 0]
    return sum(finite) / len(finite) if finite else 15_000.0


def _trip_cost(
    group: list[str],
    node_map: dict,
    dm: dict,
    speed_kmh: float,
    field_avg_m: float,
) -> tuple[float, float]:
    """
    Estimated total trip cost (metres, minutes) for one vehicle serving `group`.

    Model:
      - Arrival leg: field_avg_m (vehicle → first well, proxy for depot distance)
      - Inter-well tour: nearest-neighbour TSP through all wells in group
    """
    nodes = [node_map.get(tid) for tid in group]
    nodes = [n for n in nodes if n is not None]

    if not nodes:
        return 0.0, 0.0

    # Arrival leg — same for any group size
    arrival_m = field_avg_m

    # Inter-well TSP (nearest-neighbour)
    if len(nodes) == 1:
        tour_m = 0.0
    else:
        # Find distinct nodes (same-node tasks collapse to 1 visit)
        distinct = list(dict.fromkeys(nodes))
        if len(distinct) == 1:
            tour_m = 0.0
        else:
            visited = [distinct[0]]
            remaining = list(distinct[1:])
            tour_m = 0.0
            while remaining:
                cur = visited[-1]
                nearest = min(remaining, key=lambda n: _get_dist(cur, n, dm))
                tour_m += _get_dist(cur, nearest, dm)
                visited.append(nearest)
                remaining.remove(nearest)

    total_m = arrival_m + tour_m
    speed_mpm = speed_kmh * 1000 / 60
    time_min = total_m / speed_mpm if speed_mpm > 0 else 0.0
    return total_m, time_min


def _build_reason(
    groups: list[list[str]],
    node_map: dict,
    dm: dict,
    baseline_km: float,
    total_km: float,
) -> str:
    saving_km = baseline_km - total_km
    multi = [g for g in groups if len(g) > 1]
    single = [g for g in groups if len(g) == 1]
    parts: list[str] = []

    if not multi:
        parts.append(
            "Объединение заявок не даёт выигрыша в рамках заданных ограничений. "
            "Раздельное обслуживание оптимально."
        )
    else:
        for g in multi:
            # Check if all tasks in this group go to the same node
            nodes = [node_map.get(tid) for tid in g]
            same_node = len(set(n for n in nodes if n is not None)) <= 1
            if same_node:
                parts.append(
                    f"Заявки {', '.join(g)} объединены — все на одну скважину, "
                    f"одна машина вместо {len(g)} отдельных выездов."
                )
            else:
                parts.append(
                    f"Заявки {', '.join(g)} объединены в один маршрут — "
                    f"скважины расположены близко друг к другу."
                )
        if single:
            flat = [tid for g in single for tid in g]
            parts.append(
                f"Заявки {', '.join(flat)} обслуживаются отдельно — "
                "территориально удалены или нарушают ограничение крюка."
            )
        if saving_km > 0.1:
            parts.append(f"Итоговая экономия: {saving_km:.1f} км.")

    return " ".join(parts)
