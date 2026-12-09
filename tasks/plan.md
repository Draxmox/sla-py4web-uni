# Implementation Plan: Sistema de Gobernanza y Auditoría de SLA — V1

Source spec: SPEC.md

## Overview

Build a complete SLA Governance and Audit System with Py4web + PyDAL (SQLite) following strict MVC architecture. The system provides CRUD for SLAs, IT Systems, and Incidents, plus a Monthly Audit module with precise penalty calculation using a pure Python engine (`sla_engine.py`).

## Architecture Decisions

- **Pure engine:** `sla_engine.py` has zero dependencies on Py4web/PyDAL — pure Python functions with `datetime`, `timedelta`, `calendar.monthrange`. Testable in isolation.
- **Snapshot immutability:** `auditoria_mensual` stores a frozen copy of `uptime_requerido`, `multa_por_hora`, and `multa_calculada` at audit time — SLA changes don't affect historical audits.
- **Incident states:** Two states only — `Abierto` (`fecha_hora_fin = None`) and `Resuelto` (with `fecha_hora_fin`).
- **Overlap resolution:** Union of intervals — merge overlapping/adjacent incidents before summing downtime minutes.
- **UTC everywhere:** All datetime stored and calculated in UTC; display converts to local if needed.
- **Auth via tags:** Py4web Auth with `auth_user_tag` — roles: `admin_ti` (full access), `auditor` (read + audit), `gerente` (read + dashboard).
- **Vertical slices:** Each feature slice = model + controller + template + test.

## Task List

### Phase 1: Foundation (Database + Auth + Engine Core)

- [ ] **Task 1: Project scaffolding & settings**
  - Description: Create `apps/sla_auditoria/` structure with `__init__.py`, `settings.py`, `common.py` (db, auth, session, tags, fixtures)
  - Acceptance:
    - [ ] `apps/sla_auditoria/__init__.py` exists and imports settings
    - [ ] `settings.py` configures SQLite DB, Auth, template folder
    - [ ] `common.py` exports `db`, `auth`, `session`, `tags`, fixtures
    - [ ] App runs with `py4web run apps` (shows welcome page)
  - Verification: `py4web run apps` starts without error; browser shows welcome
  - Dependencies: None
  - Files: `apps/sla_auditoria/__init__.py`, `settings.py`, `common.py`
  - Scope: S

- [ ] **Task 2: Database models (PyDAL tables)**
  - Description: Define all 5 tables in `models.py`: `acuerdo_sla`, `sistema_it`, `incidente_caida`, `auditoria_mensual`, plus auth tables via `auth.enable()`
  - Acceptance:
    - [ ] `acuerdo_sla`: id, nombre, descripcion, uptime_requerido (float), multa_por_hora (float), activo (bool), created_at
    - [ ] `sistema_it`: id, nombre, descripcion, sla_id (FK), activo, created_at
    - [ ] `incidente_caida`: id, sistema_id (FK), fecha_hora_inicio, fecha_hora_fin (nullable), descripcion, created_at
    - [ ] `auditoria_mensual`: id, sistema_id (FK), anio, mes, uptime_requerido_snapshot, multa_por_hora_snapshot, minutos_caida_total, uptime_real, horas_exceso, multa_calculada, cumple_sla, created_at
    - [ ] Indexes on FKs and (sistema_id, anio, mes) unique
    - [ ] `db.commit()` creates tables
  - Verification: `pytest tests/test_models.py -v` passes
  - Dependencies: Task 1
  - Files: `apps/sla_auditoria/models.py`, `tests/test_models.py`
  - Scope: M

- [ ] **Task 3: SLA Engine — core calculation functions (TDD)**
  - Description: Implement pure functions in `sla_engine.py` with comprehensive tests first
  - Acceptance:
    - [ ] `merge_intervals(intervals: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]` — merges overlapping/adjacent intervals
    - [ ] `clip_to_month(intervals, year, month) -> list[tuple[datetime, datetime]]` — clips intervals to month boundaries
    - [ ] `calculate_downtime_minutes(intervals) -> int` — sums total minutes from intervals
    - [ ] `calculate_monthly_penalty(incidentes, uptime_requerido, multa_por_hora, year, month) -> PenaltyResult` — main entry point
    - [ ] `PenaltyResult` NamedTuple with: uptime_real, minutos_permitidos, horas_exceso, multa, cumple_sla
    - [ ] All edge cases covered: leap year, midnight crossing, month crossing, open incidents (fin=None), overlaps, invalid dates (fin < inicio), empty list
  - Verification: `pytest tests/test_sla_engine.py -v` — all edge case tests pass
  - Dependencies: Task 1
  - Files: `apps/sla_auditoria/sla_engine.py`, `tests/test_sla_engine.py`
  - Scope: M

- [ ] **Task 4: Auth setup with roles via tags**
  - Description: Configure Py4web Auth in `common.py` with 3 roles using `auth_user_tag`
  - Acceptance:
    - [ ] Tags: `admin_ti`, `auditor`, `gerente` created via fixture
    - [ ] `@action.uses(auth.user)` on protected routes
    - [ ] Helper `has_role(user, role)` checks tags
    - [ ] Seed creates one user per role for testing
  - Verification: `pytest tests/test_auth.py -v` passes
  - Dependencies: Task 1
  - Files: `apps/sla_auditoria/common.py`, `tests/test_auth.py`
  - Scope: S

### Checkpoint: Foundation
- [ ] All Phase 1 tests pass (`pytest tests/test_models.py tests/test_sla_engine.py tests/test_auth.py -v`)
- [ ] App runs with `py4web run apps`
- [ ] Database tables created correctly

---

### Phase 2: CRUD Controllers + Templates

- [ ] **Task 5: SLA CRUD (acuerdo_sla)**
  - Description: Controllers and templates for SLA list, create, edit, delete, detail
  - Acceptance:
    - [ ] Routes: `/sla` (list), `/sla/create`, `/sla/<id>/edit`, `/sla/<id>/delete`, `/sla/<id>` (detail)
    - [ ] `admin_ti` can create/edit/delete; `auditor`/`gerente` read-only
    - [ ] Form validates: uptime_requerido 0-100, multa_por_hora >= 0
    - [ ] Templates: `templates/sla/list.html`, `form.html`, `detail.html`
  - Verification: `pytest tests/test_controllers.py::test_sla_crud -v`; manual browser check
  - Dependencies: Task 2, Task 4
  - Files: `apps/sla_auditoria/controllers.py`, `templates/sla/*.html`, `tests/test_controllers.py`
  - Scope: M

- [ ] **Task 6: Sistema IT CRUD (sistema_it)**
  - Description: Controllers and templates for System list, create, edit, delete (assign to SLA)
  - Acceptance:
    - [ ] Routes: `/sistema`, `/sistema/create`, `/sistema/<id>/edit`, `/sistema/<id>/delete`
    - [ ] Dropdown to select active SLA
    - [ ] `admin_ti` full access; others read-only
    - [ ] Templates: `templates/sistema/list.html`, `form.html`
  - Verification: `pytest tests/test_controllers.py::test_sistema_crud -v`
  - Dependencies: Task 5
  - Files: `controllers.py`, `templates/sistema/*.html`, `tests/test_controllers.py`
  - Scope: M

- [ ] **Task 7: Incidente CRUD (incidente_caida)**
  - Description: Controllers and templates for Incident list, create, edit, delete, detail
  - Acceptance:
    - [ ] Routes: `/incidente`, `/incidente/create`, `/incidente/<id>/edit`, `/incidente/<id>/delete`, `/incidente/<id>`
    - [ ] Form: sistema dropdown, fecha_hora_inicio (datetime-local), fecha_hora_fin (datetime-local, optional = Abierto), descripcion
    - [ ] Validation: fin > inicio if both present; inicio <= now
    - [ ] List shows state badge (Abierto/Resuelto), duration
    - [ ] `admin_ti` full; `auditor` can create/edit; `gerente` read-only
    - [ ] Templates: `templates/incidente/list.html`, `form.html`, `detail.html`
  - Verification: `pytest tests/test_controllers.py::test_incidente_crud -v`
  - Dependencies: Task 6
  - Files: `controllers.py`, `templates/incidente/*.html`, `tests/test_controllers.py`
  - Scope: M

### Checkpoint: CRUD Complete
- [ ] All CRUD tests pass
- [ ] Manual smoke test: create SLA → create System → create Incidents (open + closed, overlapping, midnight crossing)
- [ ] Auth enforcement verified per role

---

### Phase 3: Monthly Audit Module

- [ ] **Task 8: Audit generation controller + template**
  - Description: Generate monthly audit for a system/month using `sla_engine.py`
  - Acceptance:
    - [ ] Route: `/auditoria/generar` (GET form, POST generate)
    - [ ] Form: sistema dropdown, year select, month select
    - [ ] On POST: fetches all incidents for system in month (including open ones with fin=None → treat as now())
    - [ ] Calls `calculate_monthly_penalty()` with snapshot of SLA params
    - [ ] Saves `auditoria_mensual` record with all calculated fields + snapshots
    - [ ] Redirects to audit detail on success
    - [ ] `admin_ti` and `auditor` can generate; `gerente` read-only
    - [ ] Template: `templates/auditoria/form.html`
  - Verification: `pytest tests/test_controllers.py::test_audit_generate -v`; manual test with seeded data
  - Dependencies: Task 3, Task 7
  - Files: `controllers.py`, `templates/auditoria/form.html`, `tests/test_controllers.py`
  - Scope: M

- [ ] **Task 9: Audit history list + detail**
  - Description: List all audits with filters, detail view shows breakdown
  - Acceptance:
    - [ ] Route: `/auditoria` (list with filters: sistema, year, month)
    - [ ] Route: `/auditoria/<id>` (detail)
    - [ ] Detail shows: sistema, período, uptime_requerido (snapshot), uptime_real, minutos_caida_total, minutos_permitidos, horas_exceso, multa_por_hora (snapshot), multa_calculada, cumple_sla
    - [ ] List shows badge: Cumple / Incumple with multa
    - [ ] `admin_ti`/`auditor`/`gerente` all can view
    - [ ] Templates: `templates/auditoria/list.html`, `detail.html`
  - Verification: `pytest tests/test_controllers.py::test_audit_list_detail -v`
  - Dependencies: Task 8
  - Files: `controllers.py`, `templates/auditoria/list.html`, `detail.html`, `tests/test_controllers.py`
  - Scope: M

---

### Phase 4: Dashboard + Seed Data + Polish

- [ ] **Task 10: Dashboard (index)**
  - Description: Main landing page with summary stats
  - Acceptance:
    - [ ] Route: `/` (index)
    - [ ] Shows: total SLAs, total Systems, open incidents count, last 5 audits with status
    - [ ] Quick links to CRUD sections
    - [ ] Role-aware: `gerente` sees high-level; `admin_ti` sees all
    - [ ] Template: `templates/index.html`
  - Verification: Manual browser check; `pytest tests/test_e2e.py::test_dashboard -v`
  - Dependencies: Task 9
  - Files: `controllers.py`, `templates/index.html`, `templates/layout.html`, `tests/test_e2e.py`
  - Scope: S

- [ ] **Task 11: Seed data script**
  - Description: `seed_data.py` creates realistic test data
  - Acceptance:
    - [ ] Creates 3 SLAs (different uptime/multa)
    - [ ] Creates 5 Systems across SLAs
    - [ ] Creates 20+ incidents covering: normal, midnight crossing, month crossing, open, overlapping, leap year (Feb 2024)
    - [ ] Creates 3 users (one per role) with passwords
    - [ ] Run: `python -m apps.sla_auditoria.seed_data`
  - Verification: Run script, verify data in DB, audit generation works
  - Dependencies: Task 2
  - Files: `apps/sla_auditoria/seed_data.py`
  - Scope: S

- [ ] **Task 12: Layout + CSS polish**
  - Description: Clean responsive layout with plain CSS
  - Acceptance:
    - [ ] `templates/layout.html` with header, nav, main, footer
    - [ ] CSS in `<style>` block or linked `/static/style.css`
    - [ ] Responsive: works on mobile/tablet/desktop
    - [ ] Accessible: semantic HTML, contrast, focus states
    - [ ] State badges (Abierto/Resuelto, Cumple/Incumple) with color coding
    - [ ] Tables horizontal scroll on mobile
  - Verification: Manual browser test at multiple widths
  - Dependencies: Task 10
  - Files: `templates/layout.html`, `static/style.css` (or inline)
  - Scope: S

- [ ] **Task 13: E2E tests + final verification**
  - Description: Full flow tests and final quality check
  - Acceptance:
    - [ ] `tests/test_e2e.py`: full audit cycle (create SLA → System → Incidents → Generate Audit → Verify results)
    - [ ] All tests pass: `pytest tests/ -v --tb=short`
    - [ ] Coverage ≥ 90% on `sla_engine.py`, ≥ 80% overall
    - [ ] App runs cleanly: `py4web run apps`
    - [ ] No lint errors (if black/ruff available)
  - Verification: Full test suite passes
  - Dependencies: All previous
  - Files: `tests/test_e2e.py`, `tests/conftest.py`
  - Scope: M

### Checkpoint: Complete
- [ ] All tests pass
- [ ] App runs and all features work manually
- [ ] Coverage targets met
- [ ] Ready for review

---

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Py4web Auth tags behavior differs from expectation | Medium | Test auth early (Task 4); spike if needed |
| Incident overlap merging logic complex | High | TDD with exhaustive test cases first (Task 3) |
| Timezone/UTC bugs in audit generation | High | Use UTC everywhere; test with known dates |
| Py4web template syntax differences | Low | Start with simple templates; iterate |
| SQLite locking in concurrent tests | Low | Use separate test DB per test session |

## Open Questions

None — all resolved in spec approval.

---

## Implementation Order Summary

1. Foundation: Tasks 1-4 (scaffolding, models, engine, auth)
2. CRUD: Tasks 5-7 (SLA, Sistema, Incidente)
3. Audit: Tasks 8-9 (generate, list/detail)
4. Polish: Tasks 10-13 (dashboard, seed, CSS, E2E)

Each phase has a checkpoint. Vertical slices ensure working software at each step.