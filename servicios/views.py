
import json

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required


@login_required
@require_POST
def confirmar_confidencialidad(request):
    try:
        datos = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"ok": False, "error": "Solicitud inválida"},
            status=400
        )

    if datos.get("aceptado") is not True:
        return JsonResponse(
            {"ok": False, "error": "Aceptación no confirmada"},
            status=400
        )

    request.session["confidencialidad_confirmada"] = True

    return JsonResponse({"ok": True})
