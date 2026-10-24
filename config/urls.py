
from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout

from servicios.views import confirmar_confidencialidad


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        usuario = authenticate(
            request,
            username=username,
            password=password
        )

        if usuario is not None and usuario.is_active:
            # Mostrar nuevamente el aviso en cada nuevo inicio de sesión.
            request.session.pop("confidencialidad_confirmada", None)

            login(request, usuario)
            return redirect("dashboard")

        return render(request, "index.html", {
            "error": "Acceso denegado"
        })

    return render(request, "index.html")


def dashboard_view(request):
    if not request.user.is_authenticated:
        return redirect("login")

    return render(request, "dashboard/panel.html")


def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("login")

    return redirect("dashboard")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", login_view, name="login"),
    path("dashboard/", dashboard_view, name="dashboard"),
    path("logout/", logout_view, name="logout"),
path(
    "confirmar-confidencialidad/",
    confirmar_confidencialidad,
    name="confirmar_confidencialidad",
),
    
]
