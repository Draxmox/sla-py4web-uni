"""
Tests for database models.
"""

import pytest
from datetime import datetime
from apps.sla_auditoria.models import db


@pytest.fixture(scope="module")
def database():
    """Provide the database instance."""
    yield db
    # Cleanup after tests
    for table in reversed(db.tables):
        db[table].truncate()
    db.commit()


def test_acuerdo_sla_table_exists(database):
    """Test that acuerdo_sla table exists with correct fields."""
    assert "acuerdo_sla" in db.tables
    table = db.acuerdo_sla
    fields = table.fields
    expected = ["id", "nombre", "descripcion", "uptime_requerido", "multa_por_hora", "activo", "created_at"]
    for field in expected:
        assert field in fields


def test_sistema_it_table_exists(database):
    """Test that sistema_it table exists with correct fields."""
    assert "sistema_it" in db.tables
    table = db.sistema_it
    fields = table.fields
    expected = ["id", "nombre", "descripcion", "sla_id", "activo", "created_at"]
    for field in expected:
        assert field in fields


def test_incidente_caida_table_exists(database):
    """Test that incidente_caida table exists with correct fields."""
    assert "incidente_caida" in db.tables
    table = db.incidente_caida
    fields = table.fields
    expected = ["id", "sistema_id", "fecha_hora_inicio", "fecha_hora_fin", "descripcion", "created_at"]
    for field in expected:
        assert field in fields


def test_auditoria_mensual_table_exists(database):
    """Test that auditoria_mensual table exists with correct fields."""
    assert "auditoria_mensual" in db.tables
    table = db.auditoria_mensual
    fields = table.fields
    expected = [
        "id", "sistema_id", "anio", "mes",
        "uptime_requerido_snapshot", "multa_por_hora_snapshot",
        "minutos_caida_total", "uptime_real", "horas_exceso", "multa_calculada", "cumple_sla",
        "created_at"
    ]
    for field in expected:
        assert field in fields


def test_create_acuerdo_sla(database):
    """Test creating an SLA agreement."""
    now = datetime.utcnow()
    sla_id = db.acuerdo_sla.insert(
        nombre="SLA Critical",
        descripcion="Critical systems SLA",
        uptime_requerido=99.9,
        multa_por_hora=500.0,
        activo=True,
        created_at=now,
    )
    db.commit()
    assert sla_id > 0

    sla = db.acuerdo_sla(sla_id)
    assert sla.nombre == "SLA Critical"
    assert sla.uptime_requerido == 99.9
    assert sla.multa_por_hora == 500.0
    assert sla.activo is True


def test_create_sistema_it(database):
    """Test creating an IT system linked to SLA."""
    # First create SLA
    sla_id = db.acuerdo_sla.insert(
        nombre="SLA Standard",
        uptime_requerido=99.5,
        multa_por_hora=100.0,
        activo=True,
        created_at=datetime.utcnow(),
    )
    db.commit()

    # Create system
    sistema_id = db.sistema_it.insert(
        nombre="ERP System",
        descripcion="Enterprise Resource Planning",
        sla_id=sla_id,
        activo=True,
        created_at=datetime.utcnow(),
    )
    db.commit()
    assert sistema_id > 0

    sistema = db.sistema_it(sistema_id)
    assert sistema.nombre == "ERP System"
    assert sistema.sla_id == sla_id


def test_create_incidente_caida(database):
    """Test creating an incident (open and closed)."""
    sla_id = db.acuerdo_sla.insert(
        nombre="SLA Test",
        uptime_requerido=99.0,
        multa_por_hora=50.0,
        activo=True,
        created_at=datetime.utcnow(),
    )
    sistema_id = db.sistema_it.insert(
        nombre="Test System",
        sla_id=sla_id,
        activo=True,
        created_at=datetime.utcnow(),
    )
    db.commit()

    now = datetime.utcnow()
    # Closed incident
    inc_id = db.incidente_caida.insert(
        sistema_id=sistema_id,
        fecha_hora_inicio=now,
        fecha_hora_fin=now,
        descripcion="Test incident",
        created_at=now,
    )
    db.commit()

    inc = db.incidente_caida(inc_id)
    assert inc.sistema_id == sistema_id
    assert inc.fecha_hora_fin is not None

    # Open incident (fin = NULL)
    inc_open_id = db.incidente_caida.insert(
        sistema_id=sistema_id,
        fecha_hora_inicio=now,
        fecha_hora_fin=None,
        descripcion="Open incident",
        created_at=now,
    )
    db.commit()

    inc_open = db.incidente_caida(inc_open_id)
    assert inc_open.fecha_hora_fin is None


def test_create_auditoria_mensual(database):
    """Test creating a monthly audit record."""
    sla_id = db.acuerdo_sla.insert(
        nombre="SLA Audit Test",
        uptime_requerido=99.0,
        multa_por_hora=200.0,
        activo=True,
        created_at=datetime.utcnow(),
    )
    sistema_id = db.sistema_it.insert(
        nombre="Audit System",
        sla_id=sla_id,
        activo=True,
        created_at=datetime.utcnow(),
    )
    db.commit()

    audit_id = db.auditoria_mensual.insert(
        sistema_id=sistema_id,
        anio=2025,
        mes=1,
        uptime_requerido_snapshot=99.0,
        multa_por_hora_snapshot=200.0,
        minutos_caida_total=100,
        uptime_real=99.77,
        horas_exceso=0.5,
        multa_calculada=100.0,
        cumple_sla=False,
        created_at=datetime.utcnow(),
    )
    db.commit()

    audit = db.auditoria_mensual(audit_id)
    assert audit.sistema_id == sistema_id
    assert audit.anio == 2025
    assert audit.mes == 1
    assert audit.uptime_requerido_snapshot == 99.0
    assert audit.cumple_sla is False


def test_unique_sla_nombre(database):
    """Test that SLA nombre is unique."""
    now = datetime.utcnow()
    db.acuerdo_sla.insert(nombre="Unique SLA", uptime_requerido=99.0, multa_por_hora=100.0, activo=True, created_at=now)
    db.commit()

    with pytest.raises(Exception):  # PyDAL raises on unique violation
        db.acuerdo_sla.insert(nombre="Unique SLA", uptime_requerido=98.0, multa_por_hora=50.0, activo=True, created_at=now)
        db.commit()


def test_unique_sistema_nombre(database):
    """Test that sistema_it nombre is unique."""
    sla_id = db.acuerdo_sla.insert(nombre="SLA1", uptime_requerido=99.0, multa_por_hora=100.0, activo=True, created_at=datetime.utcnow())
    db.commit()

    db.sistema_it.insert(nombre="Unique System", sla_id=sla_id, activo=True, created_at=datetime.utcnow())
    db.commit()

    with pytest.raises(Exception):
        db.sistema_it.insert(nombre="Unique System", sla_id=sla_id, activo=True, created_at=datetime.utcnow())
        db.commit()