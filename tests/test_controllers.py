"""
Tests for controllers and CRUD logic.
"""

import pytest
from datetime import datetime
from apps.sla_auditoria.models import db
from apps.sla_auditoria.common import auth, tags, ROLE_ADMIN_TI, ROLE_AUDITOR, ROLE_GERENTE, has_role


@pytest.fixture(scope="module")
def db_session():
    yield db
    db.commit()


def test_role_helpers(db_session):
    """Test role checking helper functions."""
    # Insert user in auth_user
    user_id = db.auth_user.insert(
        email="admin@ti.com",
        password="password",
        first_name="Admin",
        last_name="TI",
    )
    db.commit()

    user = db.auth_user(user_id)
    tags.add(user_id, ROLE_ADMIN_TI)
    assert has_role(user, ROLE_ADMIN_TI) is True
    assert has_role(user, ROLE_AUDITOR) is False


def test_crud_acuerdo_sla(db_session):
    """Test creating, reading, updating and deleting SLA via database model operations."""
    now = datetime.utcnow()
    sla_id = db.acuerdo_sla.insert(
        nombre="Test SLA CRUD",
        descripcion="Description",
        uptime_requerido=99.9,
        multa_por_hora=150.0,
        activo=True,
        created_at=now,
    )
    db.commit()

    sla = db.acuerdo_sla(sla_id)
    assert sla.nombre == "Test SLA CRUD"

    # Update
    db(db.acuerdo_sla.id == sla_id).update(uptime_requerido=99.8)
    db.commit()
    sla_updated = db.acuerdo_sla(sla_id)
    assert sla_updated.uptime_requerido == 99.8

    # Delete
    db(db.acuerdo_sla.id == sla_id).delete()
    db.commit()
    assert db.acuerdo_sla(sla_id) is None


def test_crud_sistema_it(db_session):
    """Test creating and managing IT Systems."""
    now = datetime.utcnow()
    sla_id = db.acuerdo_sla.insert(
        nombre="SLA for System",
        uptime_requerido=99.0,
        multa_por_hora=50.0,
        activo=True,
        created_at=now,
    )
    db.commit()

    sistema_id = db.sistema_it.insert(
        nombre="Database Core",
        descripcion="Main DB",
        sla_id=sla_id,
        activo=True,
        created_at=now,
    )
    db.commit()

    sistema = db.sistema_it(sistema_id)
    assert sistema.nombre == "Database Core"
    assert sistema.sla_id == sla_id


def test_incidente_caida_lifecycle(db_session):
    """Test creating an open incident and closing it."""
    now = datetime.utcnow()
    sla_id = db.acuerdo_sla.insert(
        nombre="SLA Incident Test",
        uptime_requerido=99.0,
        multa_por_hora=100.0,
        activo=True,
        created_at=now,
    )
    sistema_id = db.sistema_it.insert(
        nombre="Web Server",
        sla_id=sla_id,
        activo=True,
        created_at=now,
    )
    db.commit()

    # Open incident
    inicio = datetime(2025, 1, 10, 10, 0)
    inc_id = db.incidente_caida.insert(
        sistema_id=sistema_id,
        fecha_hora_inicio=inicio,
        fecha_hora_fin=None,
        descripcion="Server down",
        created_at=now,
    )
    db.commit()

    inc = db.incidente_caida(inc_id)
    assert inc.fecha_hora_fin is None

    # Close incident
    fin = datetime(2025, 1, 10, 12, 0)
    db(db.incidente_caida.id == inc_id).update(fecha_hora_fin=fin)
    db.commit()

    inc_closed = db.incidente_caida(inc_id)
    assert inc_closed.fecha_hora_fin == fin
