
from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login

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


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", login_view, name="login"),
    path("dashboard/", dashboard_view, name="dashboard"),
]
