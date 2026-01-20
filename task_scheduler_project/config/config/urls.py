from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

def root_view(request):
    return JsonResponse({
        "message": "Task Scheduler API is running",
        "endpoints": [
            "/api/tasks/",
            "/api/docs/",
            "/admin/"
        ]
    })

urlpatterns = [
    path("", root_view),
    path("admin/", admin.site.urls),
    path("api/", include("tasks.urls")),
]
