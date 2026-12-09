"""
Seed Data Script for SLA Auditoría - Idempotent loading of users, roles, SLAs, systems, and incidents.
"""

from datetime import datetime
from pydal.validators import CRYPT
from apps.sla_auditoria.models import db
from apps.sla_auditoria.common import auth, tags, ROLE_ADMIN_TI, ROLE_AUDITOR, ROLE_GERENTE


def run_seed():
    print("Iniciando carga de seed data...")
# ...
    # 1. Seed Users & Roles
    users_data = [
        ("admin@sla.local", "Admin123!", "Admin", "TI", ROLE_ADMIN_TI),
        ("auditor@sla.local", "Auditor123!", "Juan", "Auditor", ROLE_AUDITOR),
        ("gerente@sla.local", "Gerente123!", "Maria", "Gerente", ROLE_GERENTE),
    ]

    crypt = CRYPT()
    for email, password, first_name, last_name, role in users_data:
        existing_user = db(db.auth_user.email == email).select().first()
        if not existing_user:
            user_id = db.auth_user.insert(
                email=email,
                password=crypt(password)[0],
                first_name=first_name,
                last_name=last_name,
            )
            db.commit()
            tags.add(user_id, role)
            print(f"Usuario creado: {email} con rol {role}")
# ...
        else:
            # Ensure role assigned
            user_id = existing_user.id
            if role not in tags.get(user_id):
                tags.add(user_id, role)
            print(f"Usuario ya existente: {email}")

    # 2. Seed SLAs
    slas_data = [
        ("Crítico 99.9%", "SLA para sistemas críticos de alta disponibilidad", 99.9, 500.0),
        ("Alto 99.5%", "SLA para sistemas importantes de negocio", 99.5, 200.0),
        ("Estándar 99.0%", "SLA para sistemas de soporte o internos", 99.0, 50.0),
    ]

    sla_ids = {}
    for nombre, descripcion, uptime, multa in slas_data:
        existing = db(db.acuerdo_sla.nombre == nombre).select().first()
        if not existing:
            s_id = db.acuerdo_sla.insert(
                nombre=nombre,
                descripcion=descripcion,
                uptime_requerido=uptime,
                multa_por_hora=multa,
                activo=True,
                created_at=datetime.utcnow(),
            )
            db.commit()
            sla_ids[nombre] = s_id
            print(f"SLA creado: {nombre}")
        else:
            sla_ids[nombre] = existing.id
            print(f"SLA ya existente: {nombre}")

    # 3. Seed Systems
    systems_data = [
        ("Core Banking API", "API principal de transacciones bancarias", "Crítico 99.9%"),
        ("Payment Gateway", "Pasarela de pagos con tarjetas", "Crítico 99.9%"),
        ("Customer Portal", "Portal web de clientes", "Alto 99.5%"),
        ("Internal Reporting", "Sistema de reportes internos", "Estándar 99.0%"),
    ]

    system_ids = {}
    for nombre, desc, sla_name in systems_data:
        existing = db(db.sistema_it.nombre == nombre).select().first()
        if not existing:
            sys_id = db.sistema_it.insert(
                nombre=nombre,
                descripcion=desc,
                sla_id=sla_ids[sla_name],
                activo=True,
                created_at=datetime.utcnow(),
            )
            db.commit()
            system_ids[nombre] = sys_id
            print(f"Sistema IT creado: {nombre}")
        else:
            system_ids[nombre] = existing.id
            print(f"Sistema IT ya existente: {nombre}")

    # 4. Seed Incidents (January 2025)
    # Clear existing incidents to keep seed idempotent and clean
    if db(db.incidente_caida).count() == 0:
        incidents_data = [
            # Core Banking: short incident, complies
            (
                system_ids["Core Banking API"],
                datetime(2025, 1, 10, 2, 0),
                datetime(2025, 1, 10, 2, 15),
                "Mantenimiento no programado menor",
            ),
            # Payment Gateway: overlapping incidents (should merge via union)
            (
                system_ids["Payment Gateway"],
                datetime(2025, 1, 12, 14, 0),
                datetime(2025, 1, 12, 16, 0),
                "Caída de red primaria",
            ),
            (
                system_ids["Payment Gateway"],
                datetime(2025, 1, 12, 15, 30),
                datetime(2025, 1, 12, 18, 0),
                "Falla en proveedor cloud (solapado)",
            ),
            # Customer Portal: heavy downtime -> breach SLA -> penalty generated
            (
                system_ids["Customer Portal"],
                datetime(2025, 1, 20, 8, 0),
                datetime(2025, 1, 20, 20, 0),
                "Incendio en centro de datos secundario (12 horas)",
            ),
            # Open incident ready to close in live demo
            (
                system_ids["Internal Reporting"],
                datetime(2025, 1, 25, 10, 0),
                None,
                "Incidente abierto en curso - pendiente resolución",
            ),
        ]

        for sys_id, inicio, fin, desc in incidents_data:
            db.incidente_caida.insert(
                sistema_id=sys_id,
                fecha_hora_inicio=inicio,
                fecha_hora_fin=fin,
                descripcion=desc,
                created_at=datetime.utcnow(),
            )
        db.commit()
        print("Incidentes de prueba creados exitosamente.")
    else:
        print("Incidentes ya existentes en la base de datos.")

    print("Seed data completado con éxito.")


if __name__ == "__main__":
    run_seed()
