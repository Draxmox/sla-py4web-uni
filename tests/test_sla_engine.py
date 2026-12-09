"""
Tests for SLA Engine - core calculation functions.
TDD: These tests define the expected behavior before implementation.
"""

import pytest
from datetime import datetime, timedelta
from typing import NamedTuple


# This will be implemented in sla_engine.py
class PenaltyResult(NamedTuple):
    uptime_real: float
    minutos_permitidos: float
    horas_exceso: float
    multa: float
    cumple_sla: bool


# Import after implementation exists
try:
    from apps.sla_auditoria.sla_engine import (
        merge_intervals,
        clip_to_month,
        calculate_downtime_minutes,
        calculate_monthly_penalty,
    )
except ImportError:
    # Will be defined after implementation
    merge_intervals = None
    clip_to_month = None
    calculate_downtime_minutes = None
    calculate_monthly_penalty = None


class TestMergeIntervals:
    """Tests for merging overlapping/adjacent intervals."""

    def test_empty_list(self):
        assert merge_intervals([]) == []

    def test_single_interval(self):
        intervals = [(datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 11, 0))]
        result = merge_intervals(intervals)
        assert result == intervals

    def test_non_overlapping_intervals(self):
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 11, 0)),
            (datetime(2025, 1, 1, 14, 0), datetime(2025, 1, 1, 15, 0)),
        ]
        result = merge_intervals(intervals)
        assert result == intervals

    def test_overlapping_intervals(self):
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 12, 0)),
            (datetime(2025, 1, 1, 11, 0), datetime(2025, 1, 1, 13, 0)),
        ]
        result = merge_intervals(intervals)
        expected = [(datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 13, 0))]
        assert result == expected

    def test_adjacent_intervals(self):
        """Intervals that touch (end == start) should merge."""
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 11, 0)),
            (datetime(2025, 1, 1, 11, 0), datetime(2025, 1, 1, 12, 0)),
        ]
        result = merge_intervals(intervals)
        expected = [(datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 12, 0))]
        assert result == expected

    def test_multiple_overlaps_chain(self):
        """Chain of overlapping intervals should merge into one."""
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 11, 0)),
            (datetime(2025, 1, 1, 10, 30), datetime(2025, 1, 1, 11, 30)),
            (datetime(2025, 1, 1, 11, 0), datetime(2025, 1, 1, 12, 0)),
        ]
        result = merge_intervals(intervals)
        expected = [(datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 12, 0))]
        assert result == expected

    def test_unsorted_input(self):
        """Input intervals may not be sorted."""
        intervals = [
            (datetime(2025, 1, 1, 14, 0), datetime(2025, 1, 1, 15, 0)),
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 12, 0)),
            (datetime(2025, 1, 1, 11, 0), datetime(2025, 1, 1, 13, 0)),
        ]
        result = merge_intervals(intervals)
        expected = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 13, 0)),
            (datetime(2025, 1, 1, 14, 0), datetime(2025, 1, 1, 15, 0)),
        ]
        assert result == expected

    def test_invalid_interval_fin_before_inicio(self):
        """Interval with fin < inicio should raise ValueError."""
        intervals = [
            (datetime(2025, 1, 1, 12, 0), datetime(2025, 1, 1, 10, 0)),
        ]
        with pytest.raises(ValueError, match="fin.*inicio"):
            merge_intervals(intervals)

    def test_invalid_interval_equal_inicio_fin(self):
        """Zero-duration interval (inicio == fin) should be valid (0 minutes)."""
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 10, 0)),
        ]
        result = merge_intervals(intervals)
        assert result == intervals


class TestClipToMonth:
    """Tests for clipping intervals to month boundaries."""

    def test_empty_list(self):
        assert clip_to_month([], 2025, 1) == []

    def test_interval_fully_inside_month(self):
        intervals = [
            (datetime(2025, 1, 10, 10, 0), datetime(2025, 1, 10, 12, 0)),
        ]
        result = clip_to_month(intervals, 2025, 1)
        assert result == intervals

    def test_interval_crossing_month_start(self):
        """Interval starting in previous month, ending in target month."""
        intervals = [
            (datetime(2024, 12, 31, 22, 0), datetime(2025, 1, 1, 2, 0)),
        ]
        result = clip_to_month(intervals, 2025, 1)
        expected = [
            (datetime(2025, 1, 1, 0, 0), datetime(2025, 1, 1, 2, 0)),
        ]
        assert result == expected

    def test_interval_crossing_month_end(self):
        """Interval starting in target month, ending in next month."""
        intervals = [
            (datetime(2025, 1, 31, 22, 0), datetime(2025, 2, 1, 2, 0)),
        ]
        result = clip_to_month(intervals, 2025, 1)
        expected = [
            (datetime(2025, 1, 31, 22, 0), datetime(2025, 2, 1, 0, 0)),
        ]
        # Note: month end is exclusive start of next day
        assert len(result) == 1
        assert result[0][0] == datetime(2025, 1, 31, 22, 0)
        assert result[0][1] == datetime(2025, 2, 1, 0, 0)

    def test_interval_spanning_multiple_months(self):
        """Interval spanning across target month entirely."""
        intervals = [
            (datetime(2024, 12, 15, 0, 0), datetime(2025, 2, 15, 0, 0)),
        ]
        result = clip_to_month(intervals, 2025, 1)
        # Should clip to full month of January 2025
        assert len(result) == 1
        assert result[0][0] == datetime(2025, 1, 1, 0, 0)
        assert result[0][1] == datetime(2025, 2, 1, 0, 0)

    def test_multiple_intervals_clipping(self):
        intervals = [
            (datetime(2024, 12, 31, 22, 0), datetime(2025, 1, 1, 2, 0)),
            (datetime(2025, 1, 15, 10, 0), datetime(2025, 1, 15, 12, 0)),
            (datetime(2025, 1, 31, 22, 0), datetime(2025, 2, 1, 2, 0)),
        ]
        result = clip_to_month(intervals, 2025, 1)
        assert len(result) == 3
        # First clipped to month start
        assert result[0][0] == datetime(2025, 1, 1, 0, 0)
        # Middle unchanged
        assert result[1] == (datetime(2025, 1, 15, 10, 0), datetime(2025, 1, 15, 12, 0))
        # Last clipped to month end
        assert result[2][1] == datetime(2025, 2, 1, 0, 0)


class TestCalculateDowntimeMinutes:
    """Tests for summing total minutes from intervals."""

    def test_empty_list(self):
        assert calculate_downtime_minutes([]) == 0

    def test_single_interval_exact_hours(self):
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 12, 0)),
        ]
        assert calculate_downtime_minutes(intervals) == 120

    def test_single_interval_partial_hours(self):
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 10, 30)),
        ]
        assert calculate_downtime_minutes(intervals) == 30

    def test_multiple_intervals(self):
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 11, 0)),  # 60 min
            (datetime(2025, 1, 1, 14, 0), datetime(2025, 1, 1, 15, 30)),  # 90 min
        ]
        assert calculate_downtime_minutes(intervals) == 150

    def test_zero_duration_interval(self):
        intervals = [
            (datetime(2025, 1, 1, 10, 0), datetime(2025, 1, 1, 10, 0)),
        ]
        assert calculate_downtime_minutes(intervals) == 0


class TestCalculateMonthlyPenalty:
    """Tests for the main penalty calculation function."""

    def create_incidente(self, inicio: datetime, fin: datetime | None = None):
        """Helper to create a mock incident object."""
        class Incidente:
            def __init__(self, inicio, fin):
                self.fecha_hora_inicio = inicio
                self.fecha_hora_fin = fin
        return Incidente(inicio, fin)

    def test_no_incidents(self):
        """No incidents = 100% uptime, no penalty."""
        result = calculate_monthly_penalty(
            incidentes=[],
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        assert result.uptime_real == 100.0
        assert abs(result.minutos_permitidos - 223.2) < 0.01  # Jan has 31 days
        assert result.horas_exceso == 0.0
        assert result.multa == 0.0
        assert result.cumple_sla is True

    def test_january_31_days(self):
        """January has 31 days = 44640 minutes."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 15, 10, 0), datetime(2025, 1, 15, 12, 0)),  # 120 min
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        # Total minutes = 31 * 24 * 60 = 44640
        # Downtime = 120 min
        # Uptime = (44640 - 120) / 44640 * 100 = 99.731...
        # Permitted = 44640 * 0.005 = 223.2 min
        # Excess = max(0, 120 - 223.2) = 0
        assert result.minutos_caida_total == 120
        assert abs(result.uptime_real - 99.731) < 0.01
        assert result.horas_exceso == 0.0
        assert result.multa == 0.0
        assert result.cumple_sla is True

    def test_february_leap_year_2024(self):
        """February 2024 (leap year) has 29 days = 41760 minutes."""
        incidents = [
            self.create_incidente(datetime(2024, 2, 15, 10, 0), datetime(2024, 2, 15, 12, 0)),  # 120 min
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.0,
            multa_por_hora=100.0,
            year=2024,
            month=2,
        )
        # Total minutes = 29 * 24 * 60 = 41760
        # Permitted = 41760 * 0.01 = 417.6 min
        # Downtime = 120 min < permitted
        assert result.minutos_caida_total == 120
        assert result.cumple_sla is True

    def test_february_non_leap_year_2025(self):
        """February 2025 (non-leap) has 28 days = 40320 minutes."""
        incidents = [
            self.create_incidente(datetime(2025, 2, 15, 10, 0), datetime(2025, 2, 15, 12, 0)),
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.0,
            multa_por_hora=100.0,
            year=2025,
            month=2,
        )
        # Total minutes = 28 * 24 * 60 = 40320
        assert result.minutos_caida_total == 120
        assert result.cumple_sla is True

    def test_incident_crossing_midnight(self):
        """Incident from 23:00 to 01:00 next day = 120 min."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 15, 23, 0), datetime(2025, 1, 16, 1, 0)),
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.9,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        assert result.minutos_caida_total == 120

    def test_incident_crossing_month_boundary(self):
        """Incident from Jan 31 23:00 to Feb 1 01:00. Only Jan portion counts for Jan audit."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 31, 23, 0), datetime(2025, 2, 1, 1, 0)),
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.9,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        # Only 60 minutes in January (23:00 to 23:59:59.999)
        assert result.minutos_caida_total == 60

    def test_open_incident(self):
        """Open incident (fin=None) should be treated as ongoing until now (or month end)."""
        # For testing, we'll use a fixed "now" - but in real code it would use datetime.utcnow()
        # The engine should accept a reference_time parameter for testability
        incidents = [
            self.create_incidente(datetime(2025, 1, 15, 10, 0), None),  # Open
        ]
        # This test will need a reference_time parameter in the actual implementation
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
            reference_time=datetime(2025, 1, 15, 14, 0),  # 4 hours later
        )
        # 4 hours = 240 minutes
        assert result.minutos_caida_total == 240

    def test_open_incident_at_month_end(self):
        """Open incident near month end - clip to month end."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 31, 22, 0), None),
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
            reference_time=datetime(2025, 2, 1, 10, 0),  # Well into next month
        )
        # Should clip to end of Jan 31: 22:00 to 23:59:59 = ~120 min
        assert result.minutos_caida_total == 120

    def test_overlapping_incidents_union(self):
        """Overlapping incidents should be merged (union) before summing."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 15, 10, 0), datetime(2025, 1, 15, 12, 0)),
            self.create_incidente(datetime(2025, 1, 15, 11, 0), datetime(2025, 1, 15, 13, 0)),  # Overlaps 1 hour
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        # Union = 10:00 to 13:00 = 180 min (not 120+120=240)
        assert result.minutos_caida_total == 180

    def test_adjacent_incidents_union(self):
        """Adjacent incidents (one ends when other starts) should merge."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 15, 10, 0), datetime(2025, 1, 15, 12, 0)),
            self.create_incidente(datetime(2025, 1, 15, 12, 0), datetime(2025, 1, 15, 14, 0)),
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        # Union = 10:00 to 14:00 = 240 min
        assert result.minutos_caida_total == 240

    def test_penalty_calculation_with_excess(self):
        """Test penalty when downtime exceeds permitted."""
        # 10 hours downtime = 600 min
        # Permitted for 99.5% in Jan (44640 min) = 223.2 min
        # Excess = 600 - 223.2 = 376.8 min = 6.28 hours
        # Penalty = 6.28 * 100 = 628.0
        incidents = [
            self.create_incidente(datetime(2025, 1, 1, 0, 0), datetime(2025, 1, 1, 10, 0)),
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        assert result.minutos_caida_total == 600
        assert abs(result.minutos_permitidos - 223.2) < 0.1
        assert abs(result.horas_exceso - 6.28) < 0.01
        assert abs(result.multa - 628.0) < 0.01
        assert result.cumple_sla is False

    def test_penalty_rounding(self):
        """Penalty should be rounded to 2 decimal places."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 1, 0, 0), datetime(2025, 1, 1, 10, 1)),  # 601 min
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        # Excess = 601 - 223.2 = 377.8 min = 6.2966... hours
        # Penalty = 629.666... -> round to 629.67
        assert result.multa == round(result.horas_exceso * 100.0, 2)

    def test_100_percent_uptime_requirement(self):
        """100% uptime required = zero permitted downtime."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 15, 10, 0), datetime(2025, 1, 15, 10, 1)),  # 1 min
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=100.0,
            multa_por_hora=100.0,
            year=2025,
            month=1,
        )
        assert result.minutos_permitidos == 0.0
        assert abs(result.horas_exceso - 1/60) < 0.001
        assert result.multa > 0
        assert result.cumple_sla is False

    def test_zero_penalty_rate(self):
        """Zero penalty rate = zero penalty even if SLA breached."""
        incidents = [
            self.create_incidente(datetime(2025, 1, 1, 0, 0), datetime(2025, 1, 1, 10, 0)),
        ]
        result = calculate_monthly_penalty(
            incidentes=incidents,
            uptime_requerido=99.5,
            multa_por_hora=0.0,
            year=2025,
            month=1,
        )
        assert result.multa == 0.0
        assert result.cumple_sla is False  # Still breached, just no financial penalty

    def test_invalid_month(self):
        """Invalid month should raise ValueError."""
        with pytest.raises(ValueError, match="mes"):
            calculate_monthly_penalty(
                incidentes=[],
                uptime_requerido=99.5,
                multa_por_hora=100.0,
                year=2025,
                month=13,
            )

    def test_invalid_year(self):
        """Invalid year (too far) should raise ValueError."""
        with pytest.raises(ValueError, match="año"):
            calculate_monthly_penalty(
                incidentes=[],
                uptime_requerido=99.5,
                multa_por_hora=100.0,
                year=1800,
                month=1,
            )

    def test_invalid_uptime_requerido(self):
        """Uptime requerido outside 0-100 should raise ValueError."""
        with pytest.raises(ValueError, match="uptime"):
            calculate_monthly_penalty(
                incidentes=[],
                uptime_requerido=101.0,
                multa_por_hora=100.0,
                year=2025,
                month=1,
            )
        with pytest.raises(ValueError, match="uptime"):
            calculate_monthly_penalty(
                incidentes=[],
                uptime_requerido=-1.0,
                multa_por_hora=100.0,
                year=2025,
                month=1,
            )

    def test_negative_multa_por_hora(self):
        """Negative penalty rate should raise ValueError."""
        with pytest.raises(ValueError, match="multa"):
            calculate_monthly_penalty(
                incidentes=[],
                uptime_requerido=99.5,
                multa_por_hora=-10.0,
                year=2025,
                month=1,
            )