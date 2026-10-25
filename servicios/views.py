
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods,
)

from .models import (
    Servicio,
    Viabilidad,
    ActualizacionViabilidad,
)


# =========================================================
# CONFIDENCIALIDAD
# =========================================================

@login_required
@require_POST
def confirmar_confidencialidad(request):
    try:
        datos = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"ok": False, "error": "Solicitud inválida."},
            status=400,
        )

    if datos.get("aceptado") is not True:
        return JsonResponse(
            {"ok": False, "error": "Aceptación no confirmada."},
            status=400,
        )

    request.session["confidencialidad_confirmada"] = True

    return JsonResponse({"ok": True})


# =========================================================
# SEGUIMIENTO DE SERVICIOS
# =========================================================

@login_required
def seguimiento_view(request):
    if not request.session.get("confidencialidad_confirmada"):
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
    if not request.session.get("confidencialidad_confirmada"):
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
    fecha_viabilidad_texto = request.POST.get(
        "fecha_viabilidad", ""
    ).strip()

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

    fecha = (
        parse_date(fecha_viabilidad_texto)
        if fecha_viabilidad_texto
        else None
    )

    if fecha_viabilidad_texto and fecha is None:
        messages.error(
            request,
            "La fecha de viabilidad no es válida.",
        )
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
# GUARDAR ACTUALIZACIÓN DE VIABILIDAD
# =========================================================

@login_required
@require_POST
def guardar_actualizacion_viabilidad(request, circuito):
    if not request.session.get("confidencialidad_confirmada"):
        return JsonResponse(
            {
                "ok": False,
                "error": "Debes confirmar la confidencialidad.",
            },
            status=403,
        )

    # Validar la fase dentro de una transacción.
    with transaction.atomic():
        servicio = get_object_or_404(
            Servicio.objects.select_for_update(),
            circuito=circuito,
        )

        if servicio.fase_actual != Servicio.Fase.VIABILIDAD:
            return JsonResponse(
                {
                    "ok": False,
                    "error": (
                        "Viabilidad ya fue cerrada. "
                        "Solo puedes consultar sus actualizaciones."
                    ),
                },
                status=409,
            )

        try:
            datos = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {
                    "ok": False,
                    "error": "Los datos enviados no son válidos.",
                },
                status=400,
            )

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

        if tipo not in ActualizacionViabilidad.TipoActualizacion.values:
            return JsonResponse(
                {
                    "ok": False,
                    "error": "Selecciona un tipo de actualización válido.",
                },
                status=400,
            )

        if estado not in ActualizacionViabilidad.EstadoActividad.values:
            return JsonResponse(
                {
                    "ok": False,
                    "error": "Selecciona un estado de actividad válido.",
                },
                status=400,
            )

        if visibilidad not in ActualizacionViabilidad.Visibilidad.values:
            return JsonResponse(
                {
                    "ok": False,
                    "error": "Selecciona una visibilidad válida.",
                },
                status=400,
            )

        if not descripcion:
            return JsonResponse(
                {
                    "ok": False,
                    "error": "La descripción de la novedad es obligatoria.",
                },
                status=400,
            )

        actualizacion = ActualizacionViabilidad.objects.create(
            circuito=servicio,
            usuario=request.user,
            tipo_actualizacion=tipo,
            estado_actividad=estado,
            descripcion=descripcion,
            motivo_bloqueo=(
                descripcion
                if tipo == ActualizacionViabilidad.TipoActualizacion.BLOQUEO
                else ""
            ),
            proxima_accion=proxima_accion,
            responsable_accion=responsable,
            visibilidad=visibilidad,
        )

    return JsonResponse(
        {
            "ok": True,
            "mensaje": "Actualización guardada correctamente.",
            "id": actualizacion.pk,
            "tipo": actualizacion.get_tipo_actualizacion_display(),
            "estado": actualizacion.get_estado_actividad_display(),
            "descripcion": actualizacion.descripcion,
            "proxima_accion": actualizacion.proxima_accion,
            "responsable": actualizacion.responsable_accion,
            "visibilidad": actualizacion.get_visibilidad_display(),
            "usuario": (
                actualizacion.usuario.get_full_name()
                or actualizacion.usuario.get_username()
            ),
            "fecha_hora": actualizacion.fecha_hora.isoformat(),
        },
        status=201,
    )


# =========================================================
# CONSULTAR HISTORIAL DE VIABILIDAD
# =========================================================

@login_required
@require_GET
def listar_actualizaciones_viabilidad(request, circuito):
    if not request.session.get("confidencialidad_confirmada"):
        return JsonResponse(
            {
                "ok": False,
                "error": "Debes confirmar la confidencialidad.",
            },
            status=403,
        )

    servicio = get_object_or_404(
        Servicio,
        circuito=circuito,
    )

    actualizaciones = (
        ActualizacionViabilidad.objects
        .filter(circuito=servicio)
        .select_related("usuario")
        .order_by("-fecha_hora")
    )

    if getattr(request.user, "tipo_usuario", None) == "CLIENTE":
        actualizaciones = actualizaciones.filter(
            visibilidad=ActualizacionViabilidad.Visibilidad.CLIENTE,
        )

    resultados = []

    for actualizacion in actualizaciones:
        resultados.append(
            {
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
        )

    return JsonResponse(
        {
            "ok": True,
            "actualizaciones": resultados,
        }
    )


# =========================================================
# DETALLE INTEGRAL Y GUARDADO DEL SERVICIO
# =========================================================

@login_required
@require_http_methods(["GET", "POST"])
def detalle_servicio_view(request, circuito):
    if not request.session.get("confidencialidad_confirmada"):
        return redirect("dashboard")

    # -----------------------------------------------------
    # PROCESAR FORMULARIOS
    # -----------------------------------------------------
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

            # ---------------------------------------------
            # AVANZAR DE VIABILIDAD A CONSTRUCCIÓN
            # ---------------------------------------------
            if accion == "siguiente":

                if servicio.fase_actual != Servicio.Fase.VIABILIDAD:
                    messages.error(
                        request,
                        "Solo puedes avanzar desde la fase actual.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

                ultima_actualizacion = (
                    ActualizacionViabilidad.objects
                    .filter(circuito=servicio)
                    .order_by("-fecha_hora")
                    .first()
                )

                if (
                    ultima_actualizacion is None
                    or ultima_actualizacion.estado_actividad
                    != ActualizacionViabilidad.EstadoActividad.COMPLETADA
                ):
                    messages.error(
                        request,
                        "La viabilidad debe tener una actualización "
                        "completada antes de avanzar.",
                    )
                    return redirect(
                        "detalle_servicio",
                        circuito=circuito,
                    )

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
                    "Viabilidad completada. El servicio pasó a "
                    "Construcción. Viabilidad queda en modo consulta.",
                )

                return redirect(
                    "detalle_servicio",
                    circuito=circuito,
                )

            # ---------------------------------------------
            # BLOQUEAR EDICIÓN DE FASES ANTERIORES
            # ---------------------------------------------
            if servicio.fase_actual != Servicio.Fase.VIABILIDAD:
                messages.error(
                    request,
                    "Esta fase ya fue cerrada. Puedes consultar sus datos, "
                    "pero no modificarlos.",
                )
                return redirect(
                    "detalle_servicio",
                    circuito=circuito,
                )

            # ---------------------------------------------
            # GUARDAR DATOS DE VIABILIDAD
            # ---------------------------------------------
            try:
                viabilidad = servicio.viabilidad
            except Viabilidad.DoesNotExist:
                messages.error(
                    request,
                    "Este servicio todavía no tiene información de viabilidad.",
                )
                return redirect(
                    "detalle_servicio",
                    circuito=circuito,
                )

            campos_obligatorios = [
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
                for campo in campos_obligatorios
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

            fecha_viabilidad = (
                parse_date(fecha_texto) if fecha_texto else None
            )

            if fecha_texto and fecha_viabilidad is None:
                messages.error(
                    request,
                    "La fecha de viabilidad no tiene un formato válido.",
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

            viabilidad.fecha_viabilidad = fecha_viabilidad
            viabilidad.save()

        messages.success(
            request,
            "Los cambios se guardaron correctamente.",
        )

        return redirect(
            "detalle_servicio",
            circuito=circuito,
        )

    # -----------------------------------------------------
    # CONSULTAR SERVICIO
    # -----------------------------------------------------
    servicio = get_object_or_404(
        Servicio.objects.select_related("viabilidad"),
        circuito=circuito,
    )

    return render(
        request,
        "gestion_servicios/detalle.html",
        {"servicio": servicio},
    )
