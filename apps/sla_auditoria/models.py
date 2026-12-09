"""
Database models for SLA Auditoría using PyDAL.
"""

from py4web import DAL, Field
from .common import db

# --- Acuerdo SLA ---
db.define_table(
    "acuerdo_sla",
    Field("nombre", "string", length=100, required=True, unique=True),
    Field("descripcion", "text"),
    Field("uptime_requerido", "double", required=True),  # percentage e.g., 99.5
    Field("multa_por_hora", "double", required=True, default=0.0),
    Field("activo", "boolean", default=True),
    Field("created_at", "datetime", required=True),
    format="%(nombre)s",
)

# --- Sistema IT ---
db.define_table(
    "sistema_it",
    Field("nombre", "string", length=100, required=True, unique=True),
    Field("descripcion", "text"),
    Field("sla_id", "reference acuerdo_sla", required=True),
    Field("activo", "boolean", default=True),
    Field("created_at", "datetime", required=True),
    format="%(nombre)s",
)

# --- Incidente Caída ---
db.define_table(
    "incidente_caida",
    Field("sistema_id", "reference sistema_it", required=True),
    Field("fecha_hora_inicio", "datetime", required=True),
    Field("fecha_hora_fin", "datetime"),  # NULL = Abierto (open incident)
    Field("descripcion", "text"),
    Field("created_at", "datetime", required=True),
    format="%(sistema_id)s - %(fecha_hora_inicio)s",
)

# --- Auditoría Mensual ---
db.define_table(
    "auditoria_mensual",
    Field("sistema_id", "reference sistema_it", required=True),
    Field("anio", "integer", required=True),
    Field("mes", "integer", required=True),  # 1-12
    # Snapshots of SLA params at audit time (immutable history)
    Field("uptime_requerido_snapshot", "double", required=True),
    Field("multa_por_hora_snapshot", "double", required=True),
    # Calculated fields
    Field("minutos_caida_total", "integer", required=True, default=0),
    Field("uptime_real", "double", required=True, default=0.0),
    Field("horas_exceso", "double", required=True, default=0.0),
    Field("multa_calculada", "double", required=True, default=0.0),
    Field("cumple_sla", "boolean", required=True, default=True),
    Field("created_at", "datetime", required=True),
    # Unique constraint: one audit per system per month
    format="%(sistema_id)s - %(anio)s/%(mes)02d",
)

# Indexes for performance
db.acuerdo_sla.nombre.requires = []
db.sistema_it.sla_id.requires = []
db.incidente_caida.sistema_id.requires = []
db.auditoria_mensual.sistema_id.requires = []

# Commit to create tables
db.commit()

# Verify tables exist
print("Tables created:", db.tables)