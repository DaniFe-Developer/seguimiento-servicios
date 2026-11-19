
from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout

from servicios.views import (
    confirmar_confidencialidad,
    seguimiento_view,
    agregar_servicio_view,
    guardar_actualizacion_viabilidad,
    listar_actualizaciones_viabilidad,
    guardar_actualizacion_construccion,
    listar_actualizaciones_construccion,
    detalle_servicio_view,
    cmdb_view,
    exportar_cmdb_excel,
    eliminar_servicio_view,
    usuarios_view,
    detalle_usuario_view,
    cambiar_estado_usuario_view,
    eliminar_usuario_view,
)


# =====================================================
# AUTENTICACIÓN
# =====================================================

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        usuario = authenticate(
            request,
            username=username,
            password=password,
        )

        if usuario is not None and usuario.is_active:
            request.session.pop("confidencialidad_confirmada", None)
            login(request, usuario)
            return redirect("dashboard")

        return render(
            request,
            "index.html",
            {"error": "Acceso denegado"},
        )

    return render(request, "index.html")


def recuperar_contrasena_view(request):
    return render(request, "recuperar_contrasena.html")


def dashboard_view(request):
    if not request.user.is_authenticated:
        return redirect("login")

    return render(request, "dashboard/panel.html")


def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("login")

    return redirect("dashboard")


# =====================================================
# RUTAS DEL SISTEMA
# =====================================================

urlpatterns = [
    path("admin/", admin.site.urls),

    # AUTENTICACIÓN
    path("", login_view, name="login"),

    path(
        "recuperar-contrasena/",
        recuperar_contrasena_view,
        name="recuperar_contrasena",
    ),

    path("dashboard/", dashboard_view, name="dashboard"),
    path("logout/", logout_view, name="logout"),

    # CONFIDENCIALIDAD
    path(
        "confirmar-confidencialidad/",
        confirmar_confidencialidad,
        name="confirmar_confidencialidad",
    ),

    # SEGUIMIENTO
    path(
        "seguimiento/",
        seguimiento_view,
        name="seguimiento",
    ),

    path(
        "agregar-servicio/",
        agregar_servicio_view,
        name="agregar_servicio",
    ),

    path(
        "servicios/<str:circuito>/detalle/",
        detalle_servicio_view,
        name="detalle_servicio",
    ),

    # VIABILIDAD
    path(
        "servicios/<str:circuito>/viabilidad/actualizaciones/",
        guardar_actualizacion_viabilidad,
        name="guardar_actualizacion_viabilidad",
    ),

    path(
        "servicios/<str:circuito>/viabilidad/historial/",
        listar_actualizaciones_viabilidad,
        name="listar_actualizaciones_viabilidad",
    ),

    # CONSTRUCCIÓN
    path(
        "servicios/<str:circuito>/construccion/actualizaciones/",
        guardar_actualizacion_construccion,
        name="guardar_actualizacion_construccion",
    ),

    path(
        "servicios/<str:circuito>/construccion/historial/",
        listar_actualizaciones_construccion,
        name="listar_actualizaciones_construccion",
    ),

    # CMDB
    path(
        "cmdb/",
        cmdb_view,
        name="cmdb",
    ),

    path(
        "cmdb/exportar/",
        exportar_cmdb_excel,
        name="exportar_cmdb_excel",
    ),

    # ELIMINAR SERVICIO
    path(
        "servicios/<str:circuito>/eliminar/",
        eliminar_servicio_view,
        name="eliminar_servicio",
    ),

    # GESTIÓN DE USUARIOS
    path(
        "usuarios/",
        usuarios_view,
        name="usuarios",
    ),

    path(
        "usuarios/nuevo/",
        detalle_usuario_view,
        name="crear_usuario",
    ),

    path(
        "usuarios/<str:id_usuario>/",
        detalle_usuario_view,
        name="detalle_usuario",
    ),

    path(
        "usuarios/<str:id_usuario>/estado/",
        cambiar_estado_usuario_view,
        name="cambiar_estado_usuario",
    ),

    path(
        "usuarios/<str:id_usuario>/eliminar/",
        eliminar_usuario_view,
        name="eliminar_usuario",
    ),
]
