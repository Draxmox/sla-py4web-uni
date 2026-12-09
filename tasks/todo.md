# Task List: Sistema de Gobernanza y Auditoría de SLA — V1

Source: tasks/plan.md

---

## Phase 1: Foundation

- [ ] **Task 1: Project scaffolding & settings**
  - Files: `apps/sla_auditoria/__init__.py`, `settings.py`, `common.py`
  - Verify: `py4web run apps` starts without error

- [ ] **Task 2: Database models (PyDAL tables)**
  - Files: `apps/sla_auditoria/models.py`, `tests/test_models.py`
  - Verify: `pytest tests/test_models.py -v` passes

- [ ] **Task 3: SLA Engine — core calculation functions (TDD)**
  - Files: `apps/sla_auditoria/sla_engine.py`, `tests/test_sla_engine.py`
  - Verify: `pytest tests/test_sla_engine.py -v` — all edge cases pass

- [ ] **Task 4: Auth setup with roles via tags**
  - Files: `apps/sla_auditoria/common.py`, `tests/test_auth.py`
  - Verify: `pytest tests/test_auth.py -v` passes

### Checkpoint: Foundation
- [ ] All Phase 1 tests pass
- [ ] App runs with `py4web run apps`
- [ ] Database tables created correctly

---

## Phase 2: CRUD Controllers + Templates

- [ ] **Task 5: SLA CRUD (acuerdo_sla)**
  - Files: `controllers.py`, `templates/sla/*.html`, `tests/test_controllers.py`
  - Verify: `pytest tests/test_controllers.py::test_sla_crud -v`

- [ ] **Task 6: Sistema IT CRUD (sistema_it)**
  - Files: `controllers.py`, `templates/sistema/*.html`, `tests/test_controllers.py`
  - Verify: `pytest tests/test_controllers.py::test_sistema_crud -v`

- [ ] **Task 7: Incidente CRUD (incidente_caida)**
  - Files: `controllers.py`, `templates/incidente/*.html`, `tests/test_controllers.py`
  - Verify: `pytest tests/test_controllers.py::test_incidente_crud -v`

### Checkpoint: CRUD Complete
- [ ] All CRUD tests pass
- [ ] Manual smoke test works
- [ ] Auth enforcement verified per role

---

## Phase 3: Monthly Audit Module

- [ ] **Task 8: Audit generation controller + template**
  - Files: `controllers.py`, `templates/auditoria/form.html`, `tests/test_controllers.py`
  - Verify: `pytest tests/test_controllers.py::test_audit_generate -v`

- [ ] **Task 9: Audit history list + detail**
  - Files: `controllers.py`, `templates/auditoria/list.html`, `detail.html`, `tests/test_controllers.py`
  - Verify: `pytest tests/test_controllers.py::test_audit_list_detail -v`

---

## Phase 4: Dashboard + Seed Data + Polish

- [ ] **Task 10: Dashboard (index)**
  - Files: `controllers.py`, `templates/index.html`, `templates/layout.html`, `tests/test_e2e.py`
  - Verify: Manual browser check; `pytest tests/test_e2e.py::test_dashboard -v`

- [ ] **Task 11: Seed data script**
  - Files: `apps/sla_auditoria/seed_data.py`
  - Verify: Run script, verify data, audit generation works

- [ ] **Task 12: Layout + CSS polish**
  - Files: `templates/layout.html`, `static/style.css`
  - Verify: Manual browser test at multiple widths

- [ ] **Task 13: E2E tests + final verification**
  - Files: `tests/test_e2e.py`, `tests/conftest.py`
  - Verify: Full test suite passes, coverage targets met

### Checkpoint: Complete
- [ ] All tests pass
- [ ] App runs and all features work manually
- [ ] Coverage targets met
- [ ] Ready for review