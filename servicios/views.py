
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .models import (
    Servicio,
    Viabilidad,
    Construccion,
    Equipos,
    ActualizacionViabilidad,
    ActualizacionConstruccion,
)


# =========================================================
# FUNCIONES AUXILIARES
# =========================================================

def confidencialidad_confirmada(request):
    return request.session.get("confidencialidad_confirmada", False)


def respuesta_error(mensaje, estado=400):
    return JsonResponse(
        {"ok": False, "error": mensaje},
        status=estado,
    )


def datos_actualizacion(actualizacion):
    return {
        "id": actualizacion.pk,
        "tipo": actualizacion.get_tipo_actualizacion_display(),
        "estado": actualizacion.get_estado_actividad_display(),
        "descripcion": actualizacion.descripcion,
        "motivo_bloqueo": actualizacion.motivo_bloqueo,
        "proxima_accion": actualizacion.proxima_accion,
        "responsable": actualizacion.responsable_accion,
        "visibilidad": actualizacion.get_visibilidad_display(),
        "usuario": (
            actualizacion.usuario.get_full_name()
            or actualizacion.usuario.get_username()
        ),
        "fecha_hora": actualizacion.fecha_hora.isoformat(),
    }


def crear_actualizacion(request, circuito, modelo, fase):
    """
    Guarda una actualización de Viabilidad o Construcción.
    La fase debe seguir activa para aceptar cambios.
    """
    if not confidencialidad_confirmada(request):
        return respuesta_error(
            "Debes confirmar la confidencialidad.",
            403,
        )

    if getattr(request.user, "tipo_usuario", None) == "CLIENTE":
        return respuesta_error(
            "Tu perfil solo puede consultar la información.",
            403,
        )

    try:
        datos = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return respuesta_error("Los datos enviados no son válidos.")

    if not isinstance(datos, dict):
        return respuesta_error("El formato de los datos no es válido.")

    tipo = datos.get("tipo_actualizacion")
    estado = datos.get("estado_actividad")
    descripcion = datos.get("descripcion", "")
    proxima_accion = datos.get("proxima_accion", "")
    responsable = datos.get("responsable_accion", "")
    visibilidad = datos.get("visibilidad")

    if not isinstance(descripcion, str):
        descripcion = ""

    if not isinstance(proxima_accion, str):
        proxima_accion = ""

    if not isinstance(responsable, str):
        responsable = ""

    descripcion = descripcion.strip()
    proxima_accion = proxima_accion.strip()
    responsable = responsable.strip()

    if tipo not in modelo.TipoActualizacion.values:
        return respuesta_error(
            "Selecciona un tipo de actualización válido."
        )

    if estado not in modelo.EstadoActividad.values:
        return respuesta_error(
            "Selecciona un estado de actividad válido."
        )

    if visibilidad not in modelo.Visibilidad.values:
        return respuesta_error("Selecciona una visibilidad válida.")

    if not descripcion:
        return respuesta_error(
            "La descripción de la novedad es obligatoria."
        )

    with transaction.atomic():
        servicio = get_object_or_404(
            Servicio.objects.select_for_update(),
            circuito=circuito,
        )

        if servicio.fase_actual != fase:
            return respuesta_error(
                "La fase ya fue cerrada. Solo puedes consultar su historial.",
                409,
            )

        actualizacion = modelo.objects.create(
            circuito=servicio,
            usuario=request.user,
            tipo_actualizacion=tipo,
            estado_actividad=estado,
            descripcion=descripcion,
            motivo_bloqueo=(
                descripcion
                if tipo == modelo.TipoActualizacion.BLOQUEO
                else ""
            ),
            proxima_accion=proxima_accion,
            responsable_accion=responsable,
            visibilidad=visibilidad,
        )

    resultado = datos_actualizacion(actualizacion)
    resultado["mensaje"] = "Actualización guardada correctamente."

    return JsonResponse(
        {"ok": True, **resultado},
        status=201,
    )


def listar_actualizaciones(request, circuito, modelo, fase):
    if not confidencialidad_confirmada(request):
        return respuesta_error(
            "Debes confirmar la confidencialidad.",
            403,
        )

    servicio = get_object_or_404(Servicio, circuito=circuito)

    actualizaciones = (
        modelo.objects
        .filter(circuito=servicio)
        .select_related("usuario")
        .order_by("-fecha_hora")
    )

    if getattr(request.user, "tipo_usuario", None) == "CLIENTE":
        actualizaciones = actualizaciones.filter(
            visibilidad=modelo.Visibilidad.CLIENTE,
        )

    return JsonResponse({
        "ok": True,
        "actualizaciones": [
            datos_actualizacion(item)
            for item in actualizaciones
        ],
    })


# =========================================================
# CONFIDENCIALIDAD
# =========================================================

@login_required
@require_POST
def confirmar_confidencialidad(request):
    try:
        datos = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return respuesta_error("Solicitud inválida.")

    if not isinstance(datos, dict) or datos.get("aceptado") is not True:
        return respuesta_error("Aceptación no confirmada.")

    request.session["confidencialidad_confirmada"] = True

    return JsonResponse({"ok": True})


# =========================================================
# SEGUIMIENTO DE SERVICIOS
# =========================================================

@login_required
def seguimiento_view(request):
    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    servicios = (
        Servicio.objects
        .select_related("viabilidad")
        .order_by("-fecha_creacion")
    )

    return render(
        request,
        "gestion_servicios/Tabla_seguimiento.html",
        {"servicios": servicios},
    )


# =========================================================
# AGREGAR SERVICIO
# =========================================================

@login_required
@require_http_methods(["GET", "POST"])
def agregar_servicio_view(request):
    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    plantilla = "gestion_servicios/agregar_servicio.html"

    if request.method == "GET":
        return render(request, plantilla)

    campos_obligatorios = [
        "nit",
        "cliente",
        "servicio",
        "circuito",
        "sede",
        "departamento",
        "ciudad",
        "direccion",
        "ancho_banda",
        "tecnologia",
        "proveedor",
    ]

    datos = {
        campo: request.POST.get(campo, "").strip()
        for campo in campos_obligatorios
    }

    contratista = request.POST.get("contratista", "").strip()
    fecha_texto = request.POST.get("fecha_viabilidad", "").strip()

    if any(not valor for valor in datos.values()):
        messages.error(
            request,
            "Completa todos los campos obligatorios.",
        )
        return render(request, plantilla)

    circuito = datos["circuito"]

    if Servicio.objects.filter(circuito=circuito).exists():
        messages.error(
            request,
            f"El circuito {circuito} ya está registrado.",
        )
        return render(request, plantilla)

    fecha = parse_date(fecha_texto) if fecha_texto else None

    if fecha_texto and fecha is None:
        messages.error(request, "La fecha de viabilidad no es válida.")
        return render(request, plantilla)

    try:
        with transaction.atomic():
            nuevo_servicio = Servicio.objects.create(
                circuito=circuito,
                fase_actual=Servicio.Fase.VIABILIDAD,
                porcentaje_avance=0,
                estado_servicio=Servicio.Estado.ACTIVO,
            )

            Viabilidad.objects.create(
                circuito=nuevo_servicio,
                nit=datos["nit"],
                cliente=datos["cliente"],
                servicio=datos["servicio"],
                sede=datos["sede"],
                departamento=datos["departamento"],
                ciudad=datos["ciudad"],
                direccion=datos["direccion"],
                ancho_banda=datos["ancho_banda"],
                tecnologia=datos["tecnologia"],
                proveedor=datos["proveedor"],
                contratista=contratista,
                fecha_viabilidad=fecha,
            )

    except IntegrityError:
        messages.error(
            request,
            "No se pudo guardar el servicio. "
            "Verifica si el circuito ya existe y revisa los datos.",
        )
        return render(request, plantilla)

    messages.success(
        request,
        f"El circuito {circuito} se guardó correctamente.",
    )

    return redirect("seguimiento")


# =========================================================
# ACTUALIZACIONES DE VIABILIDAD
# =========================================================

@login_required
@require_POST
def guardar_actualizacion_viabilidad(request, circuito):
    return crear_actualizacion(
        request,
        circuito,
        ActualizacionViabilidad,
        Servicio.Fase.VIABILIDAD,
    )


@login_required
@require_GET
def listar_actualizaciones_viabilidad(request, circuito):
    return listar_actualizaciones(
        request,
        circuito,
        ActualizacionViabilidad,
        Servicio.Fase.VIABILIDAD,
    )


# =========================================================
# ACTUALIZACIONES DE CONSTRUCCIÓN
# =========================================================

@login_required
@require_POST
def guardar_actualizacion_construccion(request, circuito):
    return crear_actualizacion(
        request,
        circuito,
        ActualizacionConstruccion,
        Servicio.Fase.CONSTRUCCION,
    )


@login_required
@require_GET
def listar_actualizaciones_construccion(request, circuito):
    return listar_actualizaciones(
        request,
        circuito,
        ActualizacionConstruccion,
        Servicio.Fase.CONSTRUCCION,
    )


# =========================================================
# DETALLE INTEGRAL Y GUARDADO DEL SERVICIO
# =========================================================

@login_required
@require_http_methods(["GET", "POST"])
def detalle_servicio_view(request, circuito):
    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    if request.method == "POST":
        if getattr(request.user, "tipo_usuario", None) == "CLIENTE":
            messages.error(
                request,
                "Tu perfil solo puede consultar la información del servicio.",
            )
            return redirect("detalle_servicio", circuito=circuito)

        accion = request.POST.get("accion", "guardar")

        with transaction.atomic():
            servicio = get_object_or_404(
                Servicio.objects.select_for_update(),
                circuito=circuito,
            )

            fase = servicio.fase_actual

            # Avanzar a la siguiente fase del ciclo de vida.
            if accion == "siguiente":

                # VIABILIDAD -> CONSTRUCCION
                if fase == Servicio.Fase.VIABILIDAD:
                    ultima = (
                        ActualizacionViabilidad.objects
                        .filter(circuito=servicio)
                        .order_by("-fecha_hora")
                        .first()
                    )

                    if (
                        ultima is None
                        or ultima.estado_actividad
                        != ActualizacionViabilidad.EstadoActividad.COMPLETADA
                    ):
                        messages.error(
                            request,
                            "Debes registrar una actualización de Viabilidad "
                            "completada antes de avanzar.",
                        )
                        return redirect(
                            "detalle_servicio",
                            circuito=circuito,
                        )

                    Construccion.objects.get_or_create(circuito=servicio)
                    servicio.fase_actual = Servicio.Fase.CONSTRUCCION
                    servicio.porcentaje_avance = 20
                    servicio.save(
                        update_fields=[
                            "fase_actual",
                            "porcentaje_avance",
                            "fecha_actualizacion",
                        ]
                    )

                    messages.success(
                        request,
                        "Viabilidad completada. El servicio pasó a Construcción.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

                # CONSTRUCCION -> EQUIPOS
                if fase == Servicio.Fase.CONSTRUCCION:
                    ultima = (
                        ActualizacionConstruccion.objects
                        .filter(circuito=servicio)
                        .order_by("-fecha_hora")
                        .first()
                    )

                    if (
                        ultima is None
                        or ultima.estado_actividad
                        != ActualizacionConstruccion.EstadoActividad.COMPLETADA
                    ):
                        messages.error(
                            request,
                            "Debes registrar una actualización de Construcción "
                            "con estado Completada antes de avanzar a Equipos.",
                        )
                        return redirect(
                            "detalle_servicio",
                            circuito=circuito,
                        )

                    Equipos.objects.get_or_create(circuito=servicio)
                    servicio.fase_actual = Servicio.Fase.EQUIPOS
                    servicio.porcentaje_avance = 40
                    servicio.save(
                        update_fields=[
                            "fase_actual",
                            "porcentaje_avance",
                            "fecha_actualizacion",
                        ]
                    )

                    messages.success(
                        request,
                        "Construcción completada. El servicio pasó a Equipos.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

                messages.error(
                    request,
                    "No se puede avanzar desde la fase actual.",
                )
                return redirect(
                    "detalle_servicio",
                    circuito=circuito,
                )

            # Guardar únicamente la fase activa.
            if fase == Servicio.Fase.VIABILIDAD:
                try:
                    viabilidad = servicio.viabilidad
                except Viabilidad.DoesNotExist:
                    messages.error(
                        request,
                        "Este servicio no tiene información de Viabilidad.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

                obligatorios = [
                    "nit",
                    "cliente",
                    "servicio",
                    "sede",
                    "departamento",
                    "ciudad",
                    "direccion",
                    "ancho_banda",
                    "tecnologia",
                    "proveedor",
                ]

                datos = {
                    campo: request.POST.get(campo, "").strip()
                    for campo in obligatorios
                }

                if any(not valor for valor in datos.values()):
                    messages.error(
                        request,
                        "Completa todos los campos obligatorios antes de guardar.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

                fecha_texto = request.POST.get(
                    "fecha_viabilidad", ""
                ).strip()
                fecha = parse_date(fecha_texto) if fecha_texto else None

                if fecha_texto and fecha is None:
                    messages.error(
                        request,
                        "La fecha de Viabilidad no tiene un formato válido.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

                for campo, valor in datos.items():
                    setattr(viabilidad, campo, valor)

                viabilidad.contratista = request.POST.get(
                    "contratista", ""
                ).strip()
                viabilidad.fecha_viabilidad = fecha
                viabilidad.save()

            elif fase == Servicio.Fase.CONSTRUCCION:
                construccion, _ = Construccion.objects.get_or_create(
                    circuito=servicio,
                )

                campos_construccion = [
                    "nodo_a",
                    "odf_externo",
                    "posiciones_externas",
                    "nodo_b",
                    "odf_interno",
                    "posiciones_internas",
                ]

                for campo in campos_construccion:
                    setattr(
                        construccion,
                        campo,
                        request.POST.get(campo, "").strip(),
                    )

                fecha_texto = request.POST.get(
                    "fecha_construccion", ""
                ).strip()
                fecha = parse_date(fecha_texto) if fecha_texto else None

                if fecha_texto and fecha is None:
                    messages.error(
                        request,
                        "La fecha de Construcción no tiene un formato válido.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

                construccion.fecha_construccion = fecha
                construccion.save()

            else:
                messages.error(
                    request,
                    "Esta fase todavía no tiene habilitado el guardado.",
                )
                return redirect(
                    "detalle_servicio",
                    circuito=circuito,
                )

        messages.success(
            request,
            "Los cambios se guardaron correctamente.",
        )
        return redirect(
            "detalle_servicio",
            circuito=circuito,
        )

    # Consulta del servicio.
    servicio = get_object_or_404(
        Servicio.objects.select_related(
            "viabilidad",
            "construccion",
            "equipos",
        ),
        circuito=circuito,
    )

    # Garantizar que la fase activa tenga su registro de Construcción.
    if servicio.fase_actual == Servicio.Fase.CONSTRUCCION:
        Construccion.objects.get_or_create(circuito=servicio)
        servicio = get_object_or_404(
            Servicio.objects.select_related(
                "viabilidad",
                "construccion",
                "equipos",
            ),
            circuito=circuito,
        )

    return render(
        request,
        "gestion_servicios/detalle.html",
        {"servicio": servicio},
    )
