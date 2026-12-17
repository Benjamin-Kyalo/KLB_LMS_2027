"""Minimal CORS middleware so the React app can call the Django REST API.

Implemented with Django/Python only; no third-party CORS package is required.
"""

from django.conf import settings
from django.http import HttpResponse


class CorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.META.get("HTTP_ORIGIN")
        if origin not in getattr(settings, "CORS_ALLOWED_ORIGINS", []):
            return self.get_response(request)

        is_preflight = (
            request.method == "OPTIONS"
            and "HTTP_ACCESS_CONTROL_REQUEST_METHOD" in request.META
        )
        response = HttpResponse(status=200) if is_preflight else self.get_response(request)

        response["Access-Control-Allow-Origin"] = origin
        response["Access-Control-Allow-Credentials"] = "true"
        response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response["Access-Control-Allow-Headers"] = (
            "Authorization, Content-Type, X-CSRFToken, Accept, Origin"
        )
        response["Vary"] = "Origin"
        return response
