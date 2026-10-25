
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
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

    if request.method == "GET":
        return render(
            request,
            "gestion_servicios/agregar_servicio.html",
        )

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
    fecha_viabilidad = request.POST.get(
        "fecha_viabilidad", ""
    ).strip()

    # Validar campos obligatorios.
    if any(not valor for valor in datos.values()):
        messages.error(
            request,
            "Completa todos los campos obligatorios.",
        )
        return render(
            request,
            "gestion_servicios/agregar_servicio.html",
        )

    circuito = datos["circuito"]

    # Validar que el circuito no esté registrado.
    if Servicio.objects.filter(circuito=circuito).exists():
        messages.error(
            request,
            f"El circuito {circuito} ya está registrado.",
        )
        return render(
            request,
            "gestion_servicios/agregar_servicio.html",
        )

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
                fecha_viabilidad=fecha_viabilidad or None,
            )

    except IntegrityError:
        messages.error(
            request,
            "No se pudo guardar el servicio. "
            "Verifica si el circuito ya existe "
            "y revisa los datos enviados.",
        )
        return render(
            request,
            "gestion_servicios/agregar_servicio.html",
        )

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

    servicio = get_object_or_404(
        Servicio,
        circuito=circuito,
    )

    if servicio.fase_actual != Servicio.Fase.VIABILIDAD:
        return JsonResponse(
            {
                "ok": False,
                "error": (
                    "El servicio ya no se encuentra "
                    "en la fase de Viabilidad."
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

    # Normalizar los campos de texto.
    if not isinstance(descripcion, str):
        descripcion = ""
    if not isinstance(proxima_accion, str):
        proxima_accion = ""
    if not isinstance(responsable, str):
        responsable = ""

    descripcion = descripcion.strip()
    proxima_accion = proxima_accion.strip()
    responsable = responsable.strip()

    # Validar opciones.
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

    # Registrar la actualización con el usuario autenticado.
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
            "estado": actualizacion.get_estado_actividad_display(),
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

    # Los clientes solo pueden consultar novedades visibles
    # para el cliente.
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
