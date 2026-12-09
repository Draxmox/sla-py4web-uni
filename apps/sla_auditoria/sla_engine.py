"""
SLA Engine - Core calculation functions for SLA penalty computation.
Pure Python implementation using datetime, timedelta, and calendar.monthrange.
No external dependencies (no Py4web, no PyDAL).
"""

from __future__ import annotations
from datetime import datetime, timedelta
from calendar import monthrange
from typing import NamedTuple, Optional


class PenaltyResult(NamedTuple):
    """Result of SLA penalty calculation for one month."""
    uptime_real: float
    minutos_permitidos: float
    horas_exceso: float
    multa: float
    cumple_sla: bool
    # Additional fields for transparency
    minutos_caida_total: int
    minutos_totales_mes: int


def _validate_inputs(
    uptime_requerido: float,
    multa_por_hora: float,
    year: int,
    month: int,
) -> None:
    """Validate input parameters."""
    if not 0 <= uptime_requerido <= 100:
        raise ValueError(f"uptime_requerido must be between 0 and 100, got {uptime_requerido}")
    if multa_por_hora < 0:
        raise ValueError(f"multa_por_hora must be non-negative, got {multa_por_hora}")
    if not 1 <= month <= 12:
        raise ValueError(f"mes must be between 1 and 12, got {month}")
    if year < 1900 or year > 2100:
        raise ValueError(f"año must be between 1900 and 2100, got {year}")


def _validate_interval(inicio: datetime, fin: datetime) -> None:
    """Validate that interval is valid (fin >= inicio)."""
    if fin < inicio:
        raise ValueError(f"fecha_hora_fin ({fin}) cannot be before fecha_hora_inicio ({inicio})")


def merge_intervals(intervals: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    """
    Merge overlapping and adjacent intervals.

    Args:
        intervals: List of (inicio, fin) tuples

    Returns:
        List of merged intervals, sorted by start time

    Raises:
        ValueError: If any interval has fin < inicio
    """
    if not intervals:
        return []

    # Validate all intervals first
    for inicio, fin in intervals:
        _validate_interval(inicio, fin)

    # Sort by start time
    sorted_intervals = sorted(intervals, key=lambda x: x[0])

    merged = [sorted_intervals[0]]

    for current_inicio, current_fin in sorted_intervals[1:]:
        last_inicio, last_fin = merged[-1]

        # Check if current overlaps or is adjacent to last (current_inicio <= last_fin)
        if current_inicio <= last_fin:
            # Merge: extend the end to the maximum of both ends
            merged[-1] = (last_inicio, max(last_fin, current_fin))
        else:
            # No overlap, add as new interval
            merged.append((current_inicio, current_fin))

    return merged


def _month_boundaries(year: int, month: int) -> tuple[datetime, datetime]:
    """Get the start and end (exclusive) of a month."""
    if month == 12:
        next_year, next_month = year + 1, 1
    else:
        next_year, next_month = year, month + 1
    month_start = datetime(year, month, 1, 0, 0, 0)
    month_end = datetime(next_year, next_month, 1, 0, 0, 0)
    return month_start, month_end


def clip_to_month(
    intervals: list[tuple[datetime, datetime]],
    year: int,
    month: int,
) -> list[tuple[datetime, datetime]]:
    """
    Clip intervals to the boundaries of a specific month.

    Args:
        intervals: List of (inicio, fin) tuples
        year: Year (e.g., 2025)
        month: Month 1-12

    Returns:
        List of intervals clipped to month boundaries
    """
    if not intervals:
        return []

    month_start, month_end = _month_boundaries(year, month)
    clipped = []

    for inicio, fin in intervals:
        # Clip start to month start
        clipped_inicio = max(inicio, month_start)
        # Clip end to month end
        clipped_fin = min(fin, month_end)

        # Only keep if there's actual overlap
        if clipped_inicio < clipped_fin:
            clipped.append((clipped_inicio, clipped_fin))

    return clipped


def calculate_downtime_minutes(intervals: list[tuple[datetime, datetime]]) -> int:
    """
    Calculate total downtime in minutes from a list of intervals.

    Args:
        intervals: List of (inicio, fin) tuples (already merged and clipped)

    Returns:
        Total minutes as integer (rounded to nearest)
    """
    total_seconds = 0
    for inicio, fin in intervals:
        delta = fin - inicio
        total_seconds += delta.total_seconds()

    return int(round(total_seconds / 60))


def calculate_monthly_penalty(
    *,
    incidentes: list,
    uptime_requerido: float,
    multa_por_hora: float,
    year: int,
    month: int,
    reference_time: Optional[datetime] = None,
) -> PenaltyResult:
    """
    Calculate penalty for a given SLA in a specific month.

    Args:
        incidentes: List of incident objects with fecha_hora_inicio and fecha_hora_fin attributes
                   (fecha_hora_fin can be None for open incidents)
        uptime_requerido: Required uptime percentage (e.g., 99.5)
        multa_por_hora: Penalty per hour of excess downtime
        year: Year (e.g., 2025)
        month: Month 1-12
        reference_time: Reference time for open incidents (defaults to datetime.utcnow())

    Returns:
        PenaltyResult with all calculated fields
    """
    # Validate inputs
    _validate_inputs(uptime_requerido, multa_por_hora, year, month)

    # Use current UTC time if not provided
    if reference_time is None:
        reference_time = datetime.utcnow()

    # Get month boundaries
    month_start, month_end = _month_boundaries(year, month)
    minutos_totales_mes = monthrange(year, month)[1] * 24 * 60

    # Convert incidents to intervals
    intervals = []
    for inc in incidentes:
        inicio = inc.fecha_hora_inicio
        fin = inc.fecha_hora_fin

        # Skip incidents that start after the month ends
        if inicio > month_end:
            continue

        # For open incidents, use reference_time (clipped to month_end)
        if fin is None:
            fin = min(reference_time, month_end)

        # Skip if incident ends before month starts
        if fin < month_start:
            continue

        # Validate interval
        if fin < inicio:
            raise ValueError(f"Incident has fin ({fin}) before inicio ({inicio})")

        intervals.append((inicio, fin))

    # Merge overlapping intervals (union)
    merged_intervals = merge_intervals(intervals)

    # Clip to month boundaries
    clipped_intervals = clip_to_month(merged_intervals, year, month)

    # Calculate total downtime minutes
    minutos_caida_total = calculate_downtime_minutes(clipped_intervals)

    # Calculate uptime real
    uptime_real = ((minutos_totales_mes - minutos_caida_total) / minutos_totales_mes) * 100

    # Calculate permitted downtime minutes
    minutos_permitidos = minutos_totales_mes * ((100 - uptime_requerido) / 100)

    # Calculate excess hours
    minutos_exceso = max(0, minutos_caida_total - minutos_permitidos)
    horas_exceso = minutos_exceso / 60

    # Calculate penalty
    multa = round(horas_exceso * multa_por_hora, 2)

    # Determine compliance
    cumple_sla = minutos_caida_total <= minutos_permitidos

    return PenaltyResult(
        uptime_real=round(uptime_real, 4),
        minutos_permitidos=round(minutos_permitidos, 2),
        horas_exceso=round(horas_exceso, 4),
        multa=multa,
        cumple_sla=cumple_sla,
        minutos_caida_total=minutos_caida_total,
        minutos_totales_mes=minutos_totales_mes,
    )