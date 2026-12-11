"""
Controllers for SLA Auditoría Py4web Application.
Strict MVC: explicit routes, PyDAL queries, HTML forms, and role-based access control.
"""

from py4web import action, request, redirect, URL, Field
from pydal.validators import IS_NOT_EMPTY, IS_FLOAT_IN_RANGE, IS_INT_IN_RANGE, IS_IN_DB
from datetime import datetime
from .common import db, auth, session, fixtures, require_role, ROLE_ADMIN_TI, ROLE_AUDITOR, ROLE_GERENTE, has_role


@action("index", method=["GET"])
@action.uses("index.html", db, session, auth)
def index():
    """Dashboard principal con resumen del sistema."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))

    total_slas = db(db.acuerdo_sla).count()
    total_sistemas = db(db.sistema_it).count()
    incidentes_abiertos = db(db.incidente_caida.fecha_hora_fin == None).count()
    total_auditorias = db(db.auditoria_mensual).count()

    return dict(has_role=has_role, 
        user=user,
        total_slas=total_slas,
        total_sistemas=total_sistemas,
        incidentes_abiertos=incidentes_abiertos,
        total_auditorias=total_auditorias,
    )


# ==========================================
# ACUERDO SLA CRUD
# ==========================================

@action("sla/index", method=["GET"])
@action.uses("sla/index.html", db, session, auth)
def sla_index():
    """Listar acuerdos SLA."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))

    slas = db(db.acuerdo_sla).select(orderby=db.acuerdo_sla.nombre)
    return dict(has_role=has_role, slas=slas, user=user)


@action("sla/create", method=["GET", "POST"])
@action.uses("sla/create.html", db, session, auth)
def sla_create():
    """Crear un nuevo Acuerdo SLA (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("sla/index"))

    errors = []
    if request.method == "POST":
        nombre = request.forms.get("nombre", "").strip()
        descripcion = request.forms.get("descripcion", "").strip()
        try:
            uptime_requerido = float(request.forms.get("uptime_requerido", 0))
            multa_por_hora = float(request.forms.get("multa_por_hora", 0))
        except ValueError:
            uptime_requerido, multa_por_hora = 0.0, 0.0

        activo = True if request.forms.get("activo") == "on" else False

        if not nombre:
            errors.append("El nombre es obligatorio.")
        if not (0 <= uptime_requerido <= 100):
            errors.append("El uptime requerido debe estar entre 0 y 100.")
        if multa_por_hora < 0:
            errors.append("La multa por hora no puede ser negativa.")

        if not errors:
            try:
                db.acuerdo_sla.insert(
                    nombre=nombre,
                    descripcion=descripcion,
                    uptime_requerido=uptime_requerido,
                    multa_por_hora=multa_por_hora,
                    activo=activo,
                    created_at=datetime.utcnow(),
                )
                db.commit()
                redirect(URL("sla/index"))
            except Exception as e:
                errors.append(f"Error al guardar: {e}")

    return dict(has_role=has_role, errors=errors, user=user)


@action("sla/edit/<sla_id>", method=["GET", "POST"])
@action.uses("sla/edit.html", db, session, auth)
def sla_edit(sla_id):
    """Editar un Acuerdo SLA existente (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("sla/index"))

    sla = db.acuerdo_sla(sla_id)
    if not sla:
        redirect(URL("sla/index"))

    errors = []
    if request.method == "POST":
        nombre = request.forms.get("nombre", "").strip()
        descripcion = request.forms.get("descripcion", "").strip()
        try:
            uptime_requerido = float(request.forms.get("uptime_requerido", 0))
            multa_por_hora = float(request.forms.get("multa_por_hora", 0))
        except ValueError:
            uptime_requerido, multa_por_hora = 0.0, 0.0

        activo = True if request.forms.get("activo") == "on" else False

        if not nombre:
            errors.append("El nombre es obligatorio.")
        if not (0 <= uptime_requerido <= 100):
            errors.append("El uptime requerido debe estar entre 0 y 100.")

        if not errors:
            try:
                db(db.acuerdo_sla.id == sla_id).update(
                    nombre=nombre,
                    descripcion=descripcion,
                    uptime_requerido=uptime_requerido,
                    multa_por_hora=multa_por_hora,
                    activo=activo,
                )
                db.commit()
                redirect(URL("sla/index"))
            except Exception as e:
                errors.append(f"Error al actualizar: {e}")

    return dict(has_role=has_role, sla=sla, errors=errors, user=user)


@action("sla/delete/<sla_id>", method=["POST", "GET"])
@action.uses(db, session, auth)
def sla_delete(sla_id):
    """Eliminar un Acuerdo SLA (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("sla/index"))

    try:
        db(db.acuerdo_sla.id == sla_id).delete()
        db.commit()
    except Exception:
        pass
    redirect(URL("sla/index"))


# ==========================================
# SISTEMA IT CRUD
# ==========================================

@action("sistema/index", method=["GET"])
@action.uses("sistema/index.html", db, session, auth)
def sistema_index():
    """Listar sistemas IT con su SLA asociado."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))

    sistemas = db(db.sistema_it.sla_id == db.acuerdo_sla.id).select(
        db.sistema_it.ALL, db.acuerdo_sla.ALL, orderby=db.sistema_it.nombre
    )
   
    return dict(has_role=has_role, sistemas=sistemas, user=user)

@action("sistema/create", method=["GET", "POST"])
@action.uses("sistema/create.html", db, session, auth)
def sistema_create():
    """Crear un nuevo Sistema IT (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("sistema/index"))

    slas = db(db.acuerdo_sla.activo == True).select(orderby=db.acuerdo_sla.nombre)
    errors = []

    if request.method == "POST":
        nombre = request.forms.get("nombre", "").strip()
        descripcion = request.forms.get("descripcion", "").strip()
        try:
            sla_id = int(request.forms.get("sla_id", 0))
        except ValueError:
            sla_id = 0
        activo = True if request.forms.get("activo") == "on" else False

        if not nombre:
            errors.append("El nombre del sistema es obligatorio.")
        if not sla_id or not db.acuerdo_sla(sla_id):
            errors.append("Debe seleccionar un Acuerdo SLA válido.")

        if not errors:
            try:
                db.sistema_it.insert(
                    nombre=nombre,
                    descripcion=descripcion,
                    sla_id=sla_id,
                    activo=activo,
                    created_at=datetime.utcnow(),
                )
                db.commit()
                redirect(URL("sistema/index"))
            except Exception as e:
                errors.append(f"Error al guardar sistema: {e}")

    return dict(has_role=has_role, slas=slas, errors=errors, user=user)


@action("sistema/edit/<sistema_id>", method=["GET", "POST"])
@action.uses("sistema/edit.html", db, session, auth)
def sistema_edit(sistema_id):
    """Editar un Sistema IT (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("sistema/index"))

    sistema = db.sistema_it(sistema_id)
    if not sistema:
        redirect(URL("sistema/index"))

    slas = db(db.acuerdo_sla.activo == True).select(orderby=db.acuerdo_sla.nombre)
    errors = []

    if request.method == "POST":
        nombre = request.forms.get("nombre", "").strip()
        descripcion = request.forms.get("descripcion", "").strip()
        try:
            sla_id = int(request.forms.get("sla_id", 0))
        except ValueError:
            sla_id = 0
        activo = True if request.forms.get("activo") == "on" else False

        if not nombre:
            errors.append("El nombre del sistema es obligatorio.")
        if not sla_id or not db.acuerdo_sla(sla_id):
            errors.append("Debe seleccionar un Acuerdo SLA válido.")

        if not errors:
            try:
                db(db.sistema_it.id == sistema_id).update(
                    nombre=nombre,
                    descripcion=descripcion,
                    sla_id=sla_id,
                    activo=activo,
                )
                db.commit()
                redirect(URL("sistema/index"))
            except Exception as e:
                errors.append(f"Error al actualizar sistema: {e}")

    return dict(has_role=has_role, sistema=sistema, slas=slas, errors=errors, user=user)


@action("sistema/delete/<sistema_id>", method=["POST", "GET"])
@action.uses(db, session, auth)
def sistema_delete(sistema_id):
    """Eliminar un Sistema IT (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("sistema/index"))

    try:
        db(db.sistema_it.id == sistema_id).delete()
        db.commit()
    except Exception:
        pass
    redirect(URL("sistema/index"))


# ==========================================
# INCIDENTE CAÍDA CRUD & CIERRE
# ==========================================

@action("incidente/index", method=["GET"])
@action.uses("incidente/index.html", db, session, auth)
def incidente_index():
    """Listar incidentes de caída (abiertos y cerrados)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))

    incidentes = db(
        db.incidente_caida.sistema_id == db.sistema_it.id
    ).select(
        db.incidente_caida.ALL,
        db.sistema_it.ALL,
        orderby=~db.incidente_caida.fecha_hora_inicio,
    )
    return dict(has_role=has_role, incidentes=incidentes, user=user)


@action("incidente/create", method=["GET", "POST"])
@action.uses("incidente/create.html", db, session, auth)
def incidente_create():
    """Registrar un nuevo incidente de caída (estado abierto por defecto) (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("incidente/index"))

    sistemas = db(db.sistema_it.activo == True).select(orderby=db.sistema_it.nombre)
    errors = []

    if request.method == "POST":
        try:
            sistema_id = int(request.forms.get("sistema_id", 0))
        except ValueError:
            sistema_id = 0

        inicio_str = request.forms.get("fecha_hora_inicio", "").strip()
        descripcion = request.forms.get("descripcion", "").strip()

        if not sistema_id or not db.sistema_it(sistema_id):
            errors.append("Debe seleccionar un sistema IT válido.")

        try:
            # Parse HTML datetime-local format: YYYY-MM-DDTHH:MM
            fecha_hora_inicio = datetime.strptime(inicio_str, "%Y-%m-%dT%H:%M")
        except ValueError:
            errors.append("Formato de fecha de inicio inválido (use YYYY-MM-DD HH:MM).")

        if not errors:
            try:
                db.incidente_caida.insert(
                    sistema_id=sistema_id,
                    fecha_hora_inicio=fecha_hora_inicio,
                    fecha_hora_fin=None,  # Abierto
                    descripcion=descripcion,
                    created_at=datetime.utcnow(),
                )
                db.commit()
                redirect(URL("incidente/index"))
            except Exception as e:
                errors.append(f"Error al registrar incidente: {e}")

    return dict(has_role=has_role, sistemas=sistemas, errors=errors, user=user)


@action("incidente/cerrar/<incidente_id>", method=["GET", "POST"])
@action.uses("incidente/cerrar.html", db, session, auth)
def incidente_cerrar(incidente_id):
    """Cerrar un incidente abierto registrando fecha_hora_fin (Solo admin_ti)."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))
    if not has_role(user, ROLE_ADMIN_TI):
        redirect(URL("incidente/index"))

    incidente = db.incidente_caida(incidente_id)
    if not incidente or incidente.fecha_hora_fin is not None:
        redirect(URL("incidente/index"))

    sistema = db.sistema_it(incidente.sistema_id)
    errors = []

    if request.method == "POST":
        fin_str = request.forms.get("fecha_hora_fin", "").strip()
        try:
            fecha_hora_fin = datetime.strptime(fin_str, "%Y-%m-%dT%H:%M")
        except ValueError:
            fecha_hora_fin = None

        if not fecha_hora_fin:
            errors.append("Debe proporcionar una fecha y hora de fin válida.")
        elif fecha_hora_fin < incidente.fecha_hora_inicio:
            errors.append("La fecha de fin no puede ser anterior a la fecha de inicio.")

        if not errors:
            try:
                db(db.incidente_caida.id == incidente_id).update(
                    fecha_hora_fin=fecha_hora_fin
                )
                db.commit()
                redirect(URL("incidente/index"))
            except Exception as e:
                errors.append(f"Error al cerrar incidente: {e}")

    return dict(has_role=has_role, incidente=incidente, sistema=sistema, errors=errors, user=user)


# ==========================================
# AUDITORÍA MENSUAL Y REPORTES
# ==========================================

@action("auditoria/index", method=["GET", "POST"])
@action.uses("auditoria/index.html", db, session, auth)
def auditoria_index():
    """Módulo de Auditoría Mensual: calcular y listar auditorías."""
    user = auth.get_user()
    if not user:
        redirect(URL("auth/login"))

    sistemas = db(db.sistema_it.activo == True).select(orderby=db.sistema_it.nombre)
    errors = []
    success_msg = None

    if request.method == "POST":
        try:
            sistema_id = int(request.forms.get("sistema_id", 0))
            anio = int(request.forms.get("anio", 2025))
            mes = int(request.forms.get("mes", 1))
        except ValueError:
            sistema_id, anio, mes = 0, 2025, 1

        sistema = db.sistema_it(sistema_id)
        if not sistema:
            errors.append("Sistema IT no válido.")
        elif not (1 <= mes <= 12):
            errors.append("Mes inválido.")
        else:
            sla = db.acuerdo_sla(sistema.sla_id)
            if not sla:
                errors.append("El sistema no tiene un Acuerdo SLA asociado.")
            else:
                # Import SLA engine
                from .sla_engine import calculate_monthly_penalty

                # Fetch incidents for this system
                incidentes = db(db.incidente_caida.sistema_id == sistema_id).select()

                # Calculate penalty result
                result = calculate_monthly_penalty(
                    incidentes=incidentes,
                    uptime_requerido=sla.uptime_requerido,
                    multa_por_hora=sla.multa_por_hora,
                    year=anio,
                    month=mes,
                )

                # Check if audit already exists for this system + year + mes
                existing = db(
                    (db.auditoria_mensual.sistema_id == sistema_id) &
                    (db.auditoria_mensual.anio == anio) &
                    (db.auditoria_mensual.mes == mes)
                ).select().first()

                try:
                    if existing:
                        db(db.auditoria_mensual.id == existing.id).update(
                            uptime_requerido_snapshot=sla.uptime_requerido,
                            multa_por_hora_snapshot=sla.multa_por_hora,
                            minutos_caida_total=result.minutos_caida_total,
                            uptime_real=result.uptime_real,
                            horas_exceso=result.horas_exceso,
                            multa_calculada=result.multa,
                            cumple_sla=result.cumple_sla,
                        )
                    else:
                        db.auditoria_mensual.insert(
                            sistema_id=sistema_id,
                            anio=anio,
                            mes=mes,
                            uptime_requerido_snapshot=sla.uptime_requerido,
                            multa_por_hora_snapshot=sla.multa_por_hora,
                            minutos_caida_total=result.minutos_caida_total,
                            uptime_real=result.uptime_real,
                            horas_exceso=result.horas_exceso,
                            multa_calculada=result.multa,
                            cumple_sla=result.cumple_sla,
                            created_at=datetime.utcnow(),
                        )
                    db.commit()
                    success_msg = f"Auditoría para {sistema.nombre} ({anio}/{mes:02d}) calculada y guardada exitosamente."
                except Exception as e:
                    errors.append(f"Error al guardar auditoría: {e}")

    auditorias = db(
        db.auditoria_mensual.sistema_id == db.sistema_it.id
    ).select(
        db.auditoria_mensual.ALL,
        db.sistema_it.ALL,
        orderby=~db.auditoria_mensual.anio | ~db.auditoria_mensual.mes,
    )



    totales_por_sistema = {}
    for row in auditorias:
        sid = row.auditoria_mensual.sistema_id
        minutos = row.auditoria_mensual.minutos_caida_total or 0
        totales_por_sistema[sid] = totales_por_sistema.get(sid,0)+minutos        


    return dict(has_role=has_role, 
        sistemas=sistemas,
        auditorias=auditorias,
        errors=errors,
        success_msg=success_msg,
        user=user,
        totales_por_sistema=totales_por_sistema,
    )
