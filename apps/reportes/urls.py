from django.urls import path

from . import views

app_name = "reportes"

urlpatterns = [
    path("", views.indice, name="indice"),
    path("ocupacion/", views.ocupacion, name="ocupacion"),
    path("ingresos/", views.ingresos, name="ingresos"),
]
