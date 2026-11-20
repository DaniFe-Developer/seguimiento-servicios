import json
import logging
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods,
)

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from .models import (
    Servicio,
    Viabilidad,
    Construccion,
    Equipos,
    Migracion,
    Entrega,
    ActualizacionViabilidad,
    ActualizacionConstruccion,
    Usuario,
)

logger = logging.getLogger(__name__)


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


def es_cliente(request):
    return getattr(request.user, "tipo_usuario", None) == "3"


def es_admin(request):
    return getattr(request.user, "tipo_usuario", None) == "0"


def puede_editar(request):
    """Solo Administrador (0) y Project Manager (1) pueden modificar."""
    return getattr(request.user, "tipo_usuario", None) in ("0", "1")


def obtener_servicio(circuito):
    return get_object_or_404(
        Servicio.objects.select_related(
            "viabilidad",
            "construccion",
            "equipos",
            "migracion",
            "entrega",
        ),
        circuito=circuito,
    )


def guardar_campos_texto(request, instancia, campos):
    """
    Guarda únicamente los campos permitidos para la fase.
    No modifica campos que no estén en la lista.
    """
    for campo in campos:
        valor = request.POST.get(campo, "").strip()
        setattr(instancia, campo, valor)


def guardar_fecha(request, instancia, campo, nombre_fase, obligatoria=False):
    """
    Valida y guarda una fecha. Puede exigirse según la fase.
    Devuelve True únicamente cuando el dato cumple la validación.
    """
    fecha_texto = request.POST.get(campo, "").strip()

    if obligatoria and not fecha_texto:
        messages.error(
            request,
            f"Debes registrar la fecha de {nombre_fase} antes de continuar.",
        )
        return False

    fecha = parse_date(fecha_texto) if fecha_texto else None

    if fecha_texto and fecha is None:
        messages.error(
            request,
            f"La fecha de {nombre_fase} no tiene un formato válido.",
        )
        return False

    setattr(instancia, campo, fecha)
    return True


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


# =========================================================
# ACTUALIZACIONES E HISTORIAL DE FASES
# =========================================================

def crear_actualizacion(request, circuito, modelo, fase):
    if not confidencialidad_confirmada(request):
        return respuesta_error(
            "Debes confirmar la confidencialidad.",
            403,
        )

    if not puede_editar(request):
        return respuesta_error(
            "Tu perfil no tiene permisos para registrar actualizaciones.",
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

    if not all(
        isinstance(valor, str)
        for valor in (
            descripcion,
            proxima_accion,
            responsable,
        )
    ):
        return respuesta_error("Hay campos con un formato inválido.")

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

        if servicio.estado_servicio != Servicio.Estado.ACTIVO:
            return respuesta_error(
                "El servicio no está activo y no admite actualizaciones.",
                409,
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

    if es_cliente(request):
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

    # Esta señal solo se utiliza para confirmar
    # la creación de un servicio nuevo.
    servicio_guardado = request.session.pop(
        "coltig_servicio_guardado",
        False,
    )

    return render(
        request,
        "gestion_servicios/Tabla_seguimiento.html",
        {
            "servicios": servicios,
            "servicio_guardado": servicio_guardado,
        },
    )


# =========================================================
# AGREGAR SERVICIO
# =========================================================

@login_required
@require_http_methods(["GET", "POST"])
def agregar_servicio_view(request):
    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    # Solo Administrador y Project Manager pueden crear servicios.
    if not puede_editar(request):
        messages.error(request, "No tienes permisos para crear servicios.")
        return redirect("seguimiento")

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

    # Validar campos obligatorios.
    if any(not valor for valor in datos.values()):
        messages.error(
            request,
            "No se pudo crear el servicio. Completa todos los campos obligatorios.",
        )
        return render(request, plantilla)

    circuito = datos["circuito"]

    # Comprobar que el circuito no esté registrado.
    if Servicio.objects.filter(circuito=circuito).exists():
        messages.error(
            request,
            f"El circuito {circuito} ya está registrado.",
        )
        return render(request, plantilla)

    # Validar la fecha opcional.
    fecha = parse_date(fecha_texto) if fecha_texto else None

    if fecha_texto and fecha is None:
        messages.error(
            request,
            "La fecha de Viabilidad no es válida.",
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
        logger.exception(
            "Error de integridad al crear el servicio con circuito %s",
            circuito,
        )
        messages.error(
            request,
            "No se pudo guardar el servicio por un conflicto de integridad. "
            "Revisa la consola de Django para conocer el detalle.",
        )
        return render(request, plantilla)

    except Exception:
        logger.exception(
            "Error inesperado al crear el servicio con circuito %s",
            circuito,
        )
        messages.error(
            request,
            "Ocurrió un error al guardar el servicio. "
            "Revisa la consola de Django para conocer el detalle.",
        )
        return render(request, plantilla)

    # Confirmación exclusiva de creación de un servicio nuevo.
    request.session["coltig_servicio_guardado"] = True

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
# GUARDAR INFORMACIÓN DE CADA FASE
# =========================================================

def guardar_viabilidad(request, servicio):
    try:
        viabilidad = servicio.viabilidad
    except Viabilidad.DoesNotExist:
        messages.error(
            request,
            "Este servicio no tiene información de Viabilidad.",
        )
        return False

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
            "Completa todos los campos obligatorios de Viabilidad.",
        )
        return False

    for campo, valor in datos.items():
        setattr(viabilidad, campo, valor)

    viabilidad.contratista = request.POST.get(
        "contratista", ""
    ).strip()

    if not guardar_fecha(
        request,
        viabilidad,
        "fecha_viabilidad",
        "Viabilidad",
        obligatoria=True,
    ):
        return False

    viabilidad.save()
    return True


def guardar_construccion(request, servicio):
    construccion, _ = Construccion.objects.get_or_create(
        circuito=servicio,
    )

    campos = [
        "nodo_a",
        "odf_externo",
        "posiciones_externas",
        "nodo_b",
        "odf_interno",
        "posiciones_internas",
    ]

    guardar_campos_texto(request, construccion, campos)

    if not guardar_fecha(
        request,
        construccion,
        "fecha_construccion",
        "Construcción",
        obligatoria=True,
    ):
        return False

    construccion.save()
    return True


def guardar_equipos(request, servicio):
    equipos, _ = Equipos.objects.get_or_create(circuito=servicio)

    campos = [
        # Capa 2
        "olt",
        "ip_olt",
        "puerto_olt",
        "vlan_olt",
        "cai",
        "cto",
        "tx",
        "idu",
        "odu",
        # Capa 3
        "vprn",
        "nombre_pe",
        "ip_pe",
        "ip_red",
        "ip_cpe",
        "ip_wan",
        "sap",
        "interface",
        "vlan",
        "ip_publica",
        "loopback",
        "lan",
    ]

    guardar_campos_texto(request, equipos, campos)
    equipos.save()
    return True


def guardar_migracion(request, servicio):
    migracion, _ = Migracion.objects.get_or_create(circuito=servicio)

    campos = [
        "implantador",
        "cgp_pm",
        "pm_lider",
        "equipo",
        "serial",
        "linea",
        "adicionales",
        "plantilla_txt",
    ]

    guardar_campos_texto(request, migracion, campos)

    if not guardar_fecha(
        request,
        migracion,
        "fecha_migracion",
        "Migración",
    ):
        return False

    migracion.save()
    return True


def guardar_entrega(request, servicio):
    entrega, _ = Entrega.objects.get_or_create(circuito=servicio)

    campos = [
        "cliente_remoto",
        "cliente_sitio",
        "cedula_cliente_sitio",
    ]

    datos = {
        campo: request.POST.get(campo, "").strip()
        for campo in campos
    }

    if any(not valor for valor in datos.values()):
        messages.error(
            request,
            "Para finalizar, registra el cliente remoto, el cliente en sitio "
            "y la identificación de quien recibe el servicio.",
        )
        return False

    for campo, valor in datos.items():
        setattr(entrega, campo, valor)

    entrega.save()
    return True


# =========================================================
# AVANZAR EL CICLO DE VIDA
# =========================================================

def avanzar_fase(request, servicio):
    fase = servicio.fase_actual

    if servicio.estado_servicio != Servicio.Estado.ACTIVO:
        messages.error(
            request,
            "Solo se puede avanzar un servicio activo.",
        )
        return False

    if fase == Servicio.Fase.VIABILIDAD:
        try:
            fecha_viabilidad = servicio.viabilidad.fecha_viabilidad
        except Viabilidad.DoesNotExist:
            fecha_viabilidad = None

        if not fecha_viabilidad:
            messages.error(
                request,
                "Debes registrar la fecha de Viabilidad antes de avanzar.",
            )
            return False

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
                "con estado Completada antes de avanzar.",
            )
            return False

        Construccion.objects.get_or_create(circuito=servicio)
        servicio.fase_actual = Servicio.Fase.CONSTRUCCION
        servicio.porcentaje_avance = 20

    elif fase == Servicio.Fase.CONSTRUCCION:
        try:
            fecha_construccion = servicio.construccion.fecha_construccion
        except Construccion.DoesNotExist:
            fecha_construccion = None

        if not fecha_construccion:
            messages.error(
                request,
                "Debes registrar la fecha de Construcción antes de avanzar.",
            )
            return False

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
            return False

        Equipos.objects.get_or_create(circuito=servicio)
        servicio.fase_actual = Servicio.Fase.EQUIPOS
        servicio.porcentaje_avance = 40

    elif fase == Servicio.Fase.EQUIPOS:
        Migracion.objects.get_or_create(circuito=servicio)
        servicio.fase_actual = Servicio.Fase.MIGRACION
        servicio.porcentaje_avance = 60

    elif fase == Servicio.Fase.MIGRACION:
        Entrega.objects.get_or_create(circuito=servicio)
        servicio.fase_actual = Servicio.Fase.ENTREGA
        servicio.porcentaje_avance = 80

    elif fase == Servicio.Fase.ENTREGA:
        try:
            entrega = servicio.entrega
        except Entrega.DoesNotExist:
            entrega = None

        if (
            entrega is None
            or not (entrega.cliente_remoto or "").strip()
            or not (entrega.cliente_sitio or "").strip()
            or not (entrega.cedula_cliente_sitio or "").strip()
        ):
            messages.error(
                request,
                "No se puede finalizar el servicio. Completa los datos "
                "de quien recibe: cliente remoto, cliente en sitio e identificación.",
            )
            return False

        servicio.fase_actual = Servicio.Fase.FINALIZADO
        servicio.porcentaje_avance = 100

        # Según la regla del proyecto, un servicio finalizado
        # debe permanecer ACTIVO.
        servicio.estado_servicio = Servicio.Estado.ACTIVO

    else:
        messages.error(
            request,
            "El servicio ya llegó al final de su ciclo de vida.",
        )
        return False

    servicio.save(
        update_fields=[
            "fase_actual",
            "porcentaje_avance",
            "estado_servicio",
            "fecha_actualizacion",
        ]
    )

    messages.success(
        request,
        "La fase se completó y el ciclo de vida se actualizó.",
    )
    return True


# =========================================================
# DETALLE INTEGRAL DEL SERVICIO
# =========================================================

@login_required
@require_http_methods(["GET", "POST"])
def detalle_servicio_view(request, circuito):
    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    if request.method == "POST":
        # Solo Administrador y Project Manager pueden editar fases o cancelar.
        if not puede_editar(request):
            messages.error(
                request,
                "Tu perfil solo puede consultar la información del servicio.",
            )
            return redirect("detalle_servicio", circuito=circuito)

        with transaction.atomic():
            servicio = get_object_or_404(
                Servicio.objects.select_for_update(),
                circuito=circuito,
            )

            accion = request.POST.get("accion", "guardar")

            # Cancelación: debe procesarse antes del bloqueo general por estado.
            if accion == "cancelar":
                if servicio.estado_servicio != Servicio.Estado.ACTIVO:
                    messages.error(
                        request,
                        "Solo se pueden cancelar servicios activos.",
                    )
                    return redirect("detalle_servicio", circuito=circuito)

                motivo = request.POST.get(
                    "motivo_cancelacion", ""
                ).strip()

                if not motivo:
                    messages.error(
                        request,
                        "Debes ingresar el motivo de la cancelación.",
                    )
                    return redirect("detalle_servicio", circuito=circuito)

                servicio.estado_servicio = Servicio.Estado.CANCELADO
                servicio.fecha_cancelacion = timezone.now()
                servicio.motivo_cancelacion = motivo
                servicio.porcentaje_avance = 0

                servicio.save(
                    update_fields=[
                        "estado_servicio",
                        "fecha_cancelacion",
                        "motivo_cancelacion",
                        "porcentaje_avance",
                        "fecha_actualizacion",
                    ]
                )

                # Se conserva Viabilidad. Solo se neutralizan las fases posteriores.
                for modelo in (Construccion, Equipos, Migracion):
                    registro, _ = modelo.objects.get_or_create(
                        circuito=servicio
                    )

                    for campo in modelo._meta.concrete_fields:
                        if campo.primary_key:
                            continue

                        tipo_campo = campo.get_internal_type()

                        if tipo_campo in ("CharField", "TextField"):
                            setattr(registro, campo.name, "N/A")

                        elif tipo_campo in ("DateField", "DateTimeField"):
                            setattr(registro, campo.name, None)

                    registro.save()

                messages.success(
                    request,
                    f"El servicio {circuito} fue cancelado correctamente.",
                )
                return redirect("detalle_servicio", circuito=circuito)

            # EDICIÓN EXCEPCIONAL DE SERVICIOS FINALIZADOS
            # Solo el Administrador puede corregir cualquiera de sus fases.
            # No se modifica la fase actual ni el porcentaje de avance.
            if servicio.fase_actual == Servicio.Fase.FINALIZADO:
                if not es_admin(request):
                    messages.error(
                        request,
                        "Solo el Administrador puede editar servicios finalizados.",
                    )
                    return redirect("detalle_servicio", circuito=circuito)

                if accion != "guardar":
                    messages.error(
                        request,
                        "Un servicio finalizado solo permite guardar correcciones.",
                    )
                    return redirect("detalle_servicio", circuito=circuito)

                fase_edicion = request.POST.get("fase_edicion", "").strip()

                guardadores = {
                    Servicio.Fase.VIABILIDAD: guardar_viabilidad,
                    Servicio.Fase.CONSTRUCCION: guardar_construccion,
                    Servicio.Fase.EQUIPOS: guardar_equipos,
                    Servicio.Fase.MIGRACION: guardar_migracion,
                    Servicio.Fase.ENTREGA: guardar_entrega,
                }

                guardar_fase = guardadores.get(fase_edicion)

                if guardar_fase is None:
                    messages.error(
                        request,
                        "Selecciona una fase válida para editar.",
                    )
                    return redirect("detalle_servicio", circuito=circuito)

                guardado = guardar_fase(request, servicio)

                if guardado:
                    messages.success(
                        request,
                        f"La información de {fase_edicion} se actualizó correctamente. "
                        "El servicio conserva su estado finalizado.",
                    )

                return redirect("detalle_servicio", circuito=circuito)

            # Toda acción distinta a cancelar queda bloqueada si el servicio no está activo.
            if servicio.estado_servicio != Servicio.Estado.ACTIVO:
                messages.error(
                    request,
                    "El servicio no está activo y no admite modificaciones.",
                )
                return redirect("detalle_servicio", circuito=circuito)

            if accion == "siguiente":
                guardado_previo = False

                if servicio.fase_actual == Servicio.Fase.VIABILIDAD:
                    guardado_previo = guardar_viabilidad(request, servicio)
                elif servicio.fase_actual == Servicio.Fase.CONSTRUCCION:
                    guardado_previo = guardar_construccion(request, servicio)
                elif servicio.fase_actual == Servicio.Fase.EQUIPOS:
                    guardado_previo = guardar_equipos(request, servicio)
                elif servicio.fase_actual == Servicio.Fase.MIGRACION:
                    guardado_previo = guardar_migracion(request, servicio)
                elif servicio.fase_actual == Servicio.Fase.ENTREGA:
                    guardado_previo = guardar_entrega(request, servicio)

                if guardado_previo:
                    avanzar_fase(request, servicio)

                return redirect("detalle_servicio", circuito=circuito)

            guardado = False

            if servicio.fase_actual == Servicio.Fase.VIABILIDAD:
                guardado = guardar_viabilidad(request, servicio)

            elif servicio.fase_actual == Servicio.Fase.CONSTRUCCION:
                guardado = guardar_construccion(request, servicio)

            elif servicio.fase_actual == Servicio.Fase.EQUIPOS:
                guardado = guardar_equipos(request, servicio)

            elif servicio.fase_actual == Servicio.Fase.MIGRACION:
                guardado = guardar_migracion(request, servicio)

            elif servicio.fase_actual == Servicio.Fase.ENTREGA:
                guardado = guardar_entrega(request, servicio)

            else:
                messages.error(
                    request,
                    "El servicio ya está finalizado y no admite cambios.",
                )

        if guardado:
            messages.success(
                request,
                "Los cambios se guardaron correctamente.",
            )

        return redirect("detalle_servicio", circuito=circuito)

    servicio = obtener_servicio(circuito)

    # Crear el registro de la fase activa únicamente para servicios activos.
    if servicio.estado_servicio == Servicio.Estado.ACTIVO:
        if servicio.fase_actual == Servicio.Fase.CONSTRUCCION:
            Construccion.objects.get_or_create(circuito=servicio)

        elif servicio.fase_actual == Servicio.Fase.EQUIPOS:
            Equipos.objects.get_or_create(circuito=servicio)

        elif servicio.fase_actual == Servicio.Fase.MIGRACION:
            Migracion.objects.get_or_create(circuito=servicio)

        elif servicio.fase_actual == Servicio.Fase.ENTREGA:
            Entrega.objects.get_or_create(circuito=servicio)

    servicio = obtener_servicio(circuito)

    return render(
        request,
        "gestion_servicios/detalle.html",
        {"servicio": servicio},
    )


# =========================================================
# CMDB - CONSULTA DE CONFIGURACIÓN
# =========================================================

@login_required
def cmdb_view(request):
    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    servicios = (
        Servicio.objects
        .select_related(
            "viabilidad",
            "equipos",
        )
        .order_by("circuito")
    )

    return render(
        request,
        "cmdb/cmdb.html",
        {
            "servicios": servicios,
        },
    )


# =========================================================
# CMDB - EXPORTAR EXCEL
# =========================================================

@login_required
def exportar_cmdb_excel(request):
    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    servicios = (
        Servicio.objects
        .select_related(
            "viabilidad",
            "equipos",
        )
        .order_by("circuito")
    )

    libro = Workbook()
    hoja = libro.active
    hoja.title = "CMDB COLTIG"

    encabezados = [
        "Circuito",
        "Cliente",
        "Sede",
        "Servicio",
        "Tecnología",
        "Ancho de banda",
        "IP pública",
        "Fase",
        "Estado",
    ]

    hoja.append(encabezados)

    # Formato de encabezados.
    for celda in hoja[1]:
        celda.font = Font(
            bold=True,
            color="FFFFFF",
        )

        celda.fill = PatternFill(
            fill_type="solid",
            fgColor="17365D",
        )

        celda.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    # Registrar información de los servicios.
    for servicio in servicios:
        try:
            viabilidad = servicio.viabilidad
        except Viabilidad.DoesNotExist:
            viabilidad = None

        try:
            equipos = servicio.equipos
        except Equipos.DoesNotExist:
            equipos = None

        # Determinar fase y estado.
        if servicio.estado_servicio == Servicio.Estado.CANCELADO:
            fase = "CANCELADO"
            estado = "INACTIVO"

        else:
            fase = servicio.get_fase_actual_display()

            estado = (
                "ACTIVO"
                if servicio.estado_servicio == Servicio.Estado.ACTIVO
                else "INACTIVO"
            )

        hoja.append([
            servicio.circuito,
            viabilidad.cliente if viabilidad else "",
            viabilidad.sede if viabilidad else "",
            viabilidad.servicio if viabilidad else "",
            viabilidad.tecnologia if viabilidad else "",
            viabilidad.ancho_banda if viabilidad else "",
            equipos.ip_publica if equipos else "",
            fase,
            estado,
        ])

    # Ajustar ancho de columnas.
    anchos = {
        "A": 22,
        "B": 30,
        "C": 25,
        "D": 25,
        "E": 18,
        "F": 20,
        "G": 22,
        "H": 20,
        "I": 18,
    }

    for columna, ancho in anchos.items():
        hoja.column_dimensions[columna].width = ancho

    # Configuración de la hoja.
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions

    # Generar archivo Excel.
    archivo = BytesIO()
    libro.save(archivo)
    archivo.seek(0)

    respuesta = HttpResponse(
        archivo.getvalue(),
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    )

    respuesta["Content-Disposition"] = (
        'attachment; filename="CMDB_COLTIG.xlsx"'
    )

    return respuesta
# =========================================================
# ELIMINAR SERVICIO
# =========================================================

@login_required
@require_POST
def eliminar_servicio_view(request, circuito):

    if not confidencialidad_confirmada(request):
        return redirect("dashboard")

    # Solo el Administrador puede eliminar servicios.
    if request.user.tipo_usuario != "0":
        messages.error(
            request,
            "No tienes permisos para eliminar servicios."
        )
        return redirect("seguimiento")

    servicio = get_object_or_404(
        Servicio,
        circuito=circuito
    )

    servicio.delete()

    messages.success(
        request,
        f"El servicio {circuito} fue eliminado correctamente."
    )

    return redirect("seguimiento")


# =========================================================
# GESTIÓN DE USUARIOS
# =========================================================

PERFILES_VALIDOS = {
    "0": "Administrador",
    "1": "Project Manager",
    "2": "Soporte",
    "3": "Cliente",
}


def es_administrador_usuario(usuario):
    """
    Reconoce al Administrador de COLTIG y al superusuario técnico.
    Esta función es exclusiva del módulo de gestión de usuarios.
    """
    return usuario.is_authenticated and (
        usuario.is_superuser or usuario.tipo_usuario == "0"
    )


def administrador_requerido(view_func):
    """Restringe la gestión de usuarios al Administrador."""
    from functools import wraps

    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not es_administrador_usuario(request.user):
            messages.error(
                request,
                "No tienes permisos para acceder al módulo de usuarios."
            )
            return redirect("dashboard")

        if not confidencialidad_confirmada(request):
            return redirect("dashboard")

        return view_func(request, *args, **kwargs)

    return wrapper


@login_required
def usuarios_view(request):
    """
    Administrador: listado y gestión de usuarios.
    Perfiles 1, 2 y 3: consulta exclusiva de su propia información.
    """
    # El Administrador conserva la confirmación de confidencialidad
    # antes de consultar el listado y administrar otras cuentas.
    if es_administrador_usuario(request.user):
        if not confidencialidad_confirmada(request):
            return redirect("dashboard")

        busqueda = request.GET.get("buscar", "").strip()

        usuarios = Usuario.objects.all().order_by(
            "first_name",
            "last_name",
            "username"
        )

        if busqueda:
            usuarios = usuarios.filter(
                Q(id_usuario__icontains=busqueda)
                | Q(username__icontains=busqueda)
                | Q(first_name__icontains=busqueda)
                | Q(last_name__icontains=busqueda)
                | Q(email__icontains=busqueda)
                | Q(area__icontains=busqueda)
            )

        contexto = {
            "usuarios": usuarios,
            "busqueda": busqueda,
            "total_usuarios": Usuario.objects.count(),
            "usuarios_activos": Usuario.objects.filter(
                is_active=True
            ).count(),
            "usuarios_inactivos": Usuario.objects.filter(
                is_active=False
            ).count(),
            "perfiles": PERFILES_VALIDOS,
        }

        return render(
            request,
            "usuarios/tabla_usuarios.html",
            contexto
        )

    if getattr(request.user, "tipo_usuario", None) in ("1", "2", "3"):
        return render(
            request,
            "usuarios/detalle_usuario.html",
            {
                "usuario": request.user,
                "es_edicion": False,
                "solo_consulta": True,
                "perfiles": PERFILES_VALIDOS,
            }
        )

    messages.error(
        request,
        "Tu perfil no tiene permisos para acceder a este módulo."
    )
    return redirect("dashboard")


@administrador_requerido
def detalle_usuario_view(request, id_usuario=None):
    """
    Formulario reutilizable para crear y editar usuarios.
    La cédula, que es la clave primaria, no se modifica al editar.
    """
    es_edicion = id_usuario is not None
    usuario = (
        get_object_or_404(Usuario, id_usuario=id_usuario)
        if es_edicion
        else None
    )

    if request.method == "POST":
        datos = request.POST

        cedula = datos.get("id_usuario", "").strip()
        username = datos.get("username", "").strip()
        nombre = datos.get("first_name", "").strip()
        apellido = datos.get("last_name", "").strip()
        correo = datos.get("email", "").strip()
        area = datos.get("area", "").strip()
        perfil = datos.get("tipo_usuario", "").strip()
        password = datos.get("password", "")
        confirmar_password = datos.get("confirmar_password", "")

        errores = []

        if not es_edicion:
            if not cedula:
                errores.append("La cédula es obligatoria.")
            elif Usuario.objects.filter(id_usuario=cedula).exists():
                errores.append(
                    "Ya existe un usuario con esa cédula."
                )

        if not username:
            errores.append(
                "El nombre de usuario es obligatorio."
            )
        elif Usuario.objects.filter(
            username=username
        ).exclude(
            pk=usuario.pk if usuario else None
        ).exists():
            errores.append(
                "Ese nombre de usuario ya está registrado."
            )

        if perfil not in PERFILES_VALIDOS:
            errores.append("Selecciona un perfil válido.")

        if not es_edicion and not password:
            errores.append("La contraseña es obligatoria.")

        if password:
            if password != confirmar_password:
                errores.append("Las contraseñas no coinciden.")
            else:
                candidato = usuario or Usuario(
                    id_usuario=cedula,
                    username=username,
                    email=correo,
                    first_name=nombre,
                    last_name=apellido,
                )
                try:
                    validate_password(password, candidato)
                except ValidationError as exc:
                    errores.extend(exc.messages)

        # Un administrador no puede quitarse su propio perfil.
        if usuario and usuario.pk == request.user.pk:
            if perfil != "0":
                errores.append(
                    "No puedes quitarte tu propio perfil de Administrador."
                )

        if errores:
            for error in errores:
                messages.error(request, error)

            return render(
                request,
                "usuarios/detalle_usuario.html",
                {
                    "usuario": usuario,
                    "es_edicion": es_edicion,
                    "perfiles": PERFILES_VALIDOS,
                    "datos": datos,
                }
            )

        with transaction.atomic():
            if usuario is None:
                usuario = Usuario(
                    id_usuario=cedula,
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                )

            usuario.username = username
            usuario.first_name = nombre
            usuario.last_name = apellido
            usuario.email = correo
            usuario.area = area
            usuario.tipo_usuario = perfil

            if password:
                usuario.set_password(password)

            usuario.save()

        if password and request.user.pk == usuario.pk:
            update_session_auth_hash(request, usuario)

        messages.success(
            request,
            "Usuario actualizado correctamente."
            if es_edicion
            else "Usuario creado correctamente."
        )

        return redirect(
            "detalle_usuario",
            id_usuario=usuario.id_usuario
        )

    return render(
        request,
        "usuarios/detalle_usuario.html",
        {
            "usuario": usuario,
            "es_edicion": es_edicion,
            "perfiles": PERFILES_VALIDOS,
        }
    )


@login_required
@require_POST
@administrador_requerido
def cambiar_estado_usuario_view(request, id_usuario):
    """Activa o desactiva una cuenta; nunca elimina registros."""
    with transaction.atomic():
        usuario = get_object_or_404(
            Usuario.objects.select_for_update(),
            id_usuario=id_usuario
        )

        if usuario.pk == request.user.pk and usuario.is_active:
            messages.error(
                request,
                "No puedes desactivar tu propio usuario."
            )
            return redirect("usuarios")

        if usuario.is_active:
            if es_administrador_usuario(usuario):
                administradores_activos = Usuario.objects.filter(
                    is_active=True
                ).filter(
                    Q(tipo_usuario="0") | Q(is_superuser=True)
                ).count()

                if administradores_activos <= 1:
                    messages.error(
                        request,
                        "No puedes desactivar al último administrador activo."
                    )
                    return redirect("usuarios")

            usuario.is_active = False
            mensaje = "Usuario desactivado correctamente."
        else:
            usuario.is_active = True
            mensaje = "Usuario activado correctamente."

        usuario.save(update_fields=["is_active"])

    messages.success(request, mensaje)
    return redirect("usuarios")

@login_required
@require_POST
@administrador_requerido
def eliminar_usuario_view(request, id_usuario):
    """Elimina físicamente un usuario; solo el Administrador puede hacerlo."""
    try:
        with transaction.atomic():
            usuario = get_object_or_404(
                Usuario.objects.select_for_update(),
                id_usuario=id_usuario
            )

            # Evitar que el administrador elimine su propia cuenta.
            if usuario.pk == request.user.pk:
                messages.error(
                    request,
                    "No puedes eliminar el usuario con el que tienes la sesión iniciada."
                )
                return redirect("usuarios")

            # No permitir eliminar al último administrador activo.
            if usuario.is_active and es_administrador_usuario(usuario):
                administradores_activos = Usuario.objects.filter(
                    is_active=True
                ).filter(
                    Q(tipo_usuario="0") | Q(is_superuser=True)
                ).count()

                if administradores_activos <= 1:
                    messages.error(
                        request,
                        "No puedes eliminar al último administrador activo."
                    )
                    return redirect("usuarios")

            nombre_usuario = usuario.get_full_name() or usuario.username
            usuario.delete()

    except ProtectedError:
        messages.error(
            request,
            "No se puede eliminar este usuario porque tiene registros relacionados "
            "que están protegidos. Conserva el usuario o revisa sus relaciones "
            "antes de intentar eliminarlo."
        )
        return redirect("usuarios")

    messages.success(
        request,
        f"El usuario {nombre_usuario} fue eliminado de la base de datos."
    )
    return redirect("usuarios")

