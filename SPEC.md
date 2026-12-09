# Spec: Sistema de Gobernanza y Auditoría de SLA — V1

## Objective

Build a complete SLA Governance and Audit System with penalty calculation in Python using Py4web + PyDAL (SQLite), following strict MVC architecture on Windows 11.

**Core capabilities:**
- CRUD for SLAs, IT Systems, and Incidents
- Monthly Audit module with history and penalty calculation
- Role-based access control (admin_ti, auditor, gerente) via Py4web Auth + Tags
- SLA Engine in `sla_engine.py` with precise datetime handling (leap years, midnight/month-crossing incidents, open incidents, overlaps, invalid date validation)

**Key formulas:**
- `uptime_real = ((minutos_totales_mes - minutos_caida_total) / minutos_totales_mes) * 100`
- `minutos_permitidos = minutos_totales_mes * ((100 - uptime_requerido) / 100)`
- `horas_exceso = max(0, (minutos_caida_total - minutos_permitidos) / 60)`
- `multa = round(horas_exceso * multa_por_hora, 2)` (0.00 si cumple)

**Users:** IT administrators, auditors, and managers who need to track SLA compliance and calculate penalties automatically.

**Success:** All edge cases in SLA engine covered by pytest, app runs with `py4web run apps`, clean MVC structure.

---

## Tech Stack

- **Framework:** Py4web 1.20261107.1
- **Database:** PyDAL (SQLite) — file-based, no external server
- **Auth:** Py4web built-in Auth with role tags
- **Testing:** pytest 9.2.0
- **Python:** 3.12+
- **UI:** Plain CSS (no frameworks), server-rendered HTML templates
- **Date/Time:** Python `datetime`, `timedelta`, `calendar.monthrange` — all calculations in UTC
- **Environment:** Windows 11, PowerShell, `.venv\Scripts\python.exe`

---

## Commands

```powershell
# Run app
& .\.venv\Scripts\python.exe -m py4web run apps

# Run tests
& .\.venv\Scripts\python.exe -m pytest tests/ -v --tb=short

# Run tests with coverage
& .\.venv\Scripts\python.exe -m pytest tests/ --cov=apps/sla_auditoria --cov-report=term-missing

# Format (if black available)
& .\.venv\Scripts\python.exe -m black apps/sla_auditoria tests/
```

---

## Project Structure

```
sla-py4web-uni/
├── apps/
│   └── sla_auditoria/
│       ├── __init__.py          # App entry point
│       ├── settings.py          # Configuration (DB, Auth, Templates)
│       ├── common.py            # Shared: db, auth, session, tags, fixtures
│       ├── models.py            # Table definitions (PyDAL)
│       ├── sla_engine.py        # Core calculation engine (pure functions)
│       ├── controllers.py       # Route handlers (MVC controllers)
│       ├── seed_data.py         # Initial data loader
│       └── templates/
│           ├── layout.html      # Base template with CSS
│           ├── index.html       # Dashboard
│           ├── sla/
│           │   ├── list.html
│           │   ├── form.html
│           │   └── detail.html
│           ├── sistema/
│           │   ├── list.html
│           │   └── form.html
│           ├── incidente/
│           │   ├── list.html
│           │   ├── form.html
│           │   └── detail.html
│           └── auditoria/
│               ├── list.html
│               ├── form.html
│               └── detail.html
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # pytest fixtures (app, db, auth)
│   ├── test_sla_engine.py       # Core engine edge cases
│   ├── test_models.py           # Model validation
│   ├── test_controllers.py      # Controller integration
│   └── test_e2e.py              # Full flow tests
├── SPEC.md                      # This file
└── .venv/                       # Virtual environment (excluded from git)
```

---

## Code Style

```python
# apps/sla_auditoria/sla_engine.py
from __future__ import annotations
from datetime import datetime, timedelta
from calendar import monthrange
from typing import NamedTuple


class PenaltyResult(NamedTuple):
    """Result of SLA penalty calculation for one month."""
    uptime_real: float
    minutos_permitidos: float
    horas_exceso: float
    multa: float
    cumple_sla: bool


def calculate_monthly_penalty(
    *,
    incidentes: list[IncidenteCaida],
    uptime_requerido: float,
    multa_por_hora: float,
    year: int,
    month: int,
) -> PenaltyResult:
    """
    Calculate penalty for a given SLA in a specific month.
    
    Args:
        incidentes: List of incidents overlapping the month
        uptime_requerido: Required uptime percentage (e.g., 99.5)
        multa_por_hora: Penalty per hour of excess downtime
        year: Year (e.g., 2025)
        month: Month 1-12
        
    Returns:
        PenaltyResult with all calculated fields
    """
    minutos_totales = monthrange(year, month)[1] * 24 * 60
    # ... implementation
```

**Conventions:**
- Type hints on all public functions
- Google-style docstrings
- NamedTuple for structured returns
- Keyword-only arguments (`*`) for clarity
- Pure functions in `sla_engine.py` — no DB, no side effects
- Controllers thin, delegate to engine and models
- Templates use minimal logic, mostly display

---

## Testing Strategy

- **Framework:** pytest
- **Locations:** `tests/` directory, matching module structure
- **Coverage target:** ≥ 90% on `sla_engine.py`, ≥ 80% overall
- **Test levels:**
  - Unit: `test_sla_engine.py` — all edge cases (leap year, midnight crossing, month crossing, open incidents, overlaps, invalid dates)
  - Integration: `test_controllers.py` — CRUD flows, auth checks
  - E2E: `test_e2e.py` — Full audit cycle with seeded data
- **Fixtures:** `conftest.py` provides app, db, auth, test client
- **Run:** `pytest tests/ -v`

---

## Boundaries

- **Always:**
  - Write failing test first (TDD) for any logic in `sla_engine.py`
  - Validate all inputs in controllers and engine
  - Use UTC for all datetime storage and calculation
  - Keep `sla_engine.py` pure (no DB, no web framework imports)
  - Run `pytest` before committing
  
- **Ask first:**
  - Database schema changes (migrations)
  - Adding new dependencies to requirements
  - Changing authentication/authorization model
  
- **Never:**
  - Commit secrets or `.env` files
  - Put business logic in templates
  - Use raw SQL — use PyDAL exclusively
  - Skip tests to "make it pass"
  - Hardcode paths — use `pathlib.Path`

---

## Success Criteria

1. **App structure** — `apps/sla_auditoria/` with all 7 required Python files + templates
2. **Models** — 5 tables: `acuerdo_sla`, `sistema_it`, `incidente_caida`, `auditoria_mensual`, plus auth tables
3. **Auth** — 3 roles via tags: `admin_ti`, `auditor`, `gerente` with proper permissions
4. **Engine** — `sla_engine.py` handles all edge cases correctly (verified by tests)
5. **CRUD** — Full create/read/update/delete for SLAs, Systems, Incidents
6. **Audit** — Monthly audit generation with history view and penalty display
7. **Tests** — All engine edge cases pass, app boots with `py4web run apps`
8. **UI** — Clean, responsive HTML/CSS templates for all views

---

## Out of Scope (Deferred)

| Item | Reason |
|------|--------|
| Email/SMS notifications | V2 — requires external service config |
| Multi-tenant support | V2 — single org for V1 |
| REST API / JSON endpoints | V2 — server-rendered HTML only for V1 |
| Incident acknowledgment workflow | V2 — basic CRUD only for V1 |
| Dashboard charts/visualizations | V2 — tabular data only for V1 |
| Export to PDF/Excel | V2 — HTML view sufficient for V1 |
| Scheduled auto-audit jobs | V2 — manual trigger for V1 |

---

## Open Questions

1. **Incidente state machine:** Should incidents have states like `abierto`, `en_proceso`, `cerrado`, `cancelado`? Or just `inicio`/`fin` with `fin=null` meaning open?
2. **Overlap resolution:** When incidents overlap, should we merge them (union) or sum them? Current spec says "solapamientos" — clarify expected behavior.
3. **SLA versioning:** Can an SLA change mid-month? If so, how to handle audits spanning the change?
4. **Holiday/working hours:** Should downtime only count during business hours, or 24/7? Spec says 24/7 (`minutos_totales_mes`).

→ Please clarify these before I proceed to Phase 2 (Plan).