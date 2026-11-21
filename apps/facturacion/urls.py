from django.urls import path

from . import views

app_name = "facturacion"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("pendientes/", views.pendientes, name="pendientes"),
    path("emitir/<int:estancia_pk>/", views.emitir, name="emitir"),
    path("<int:pk>/", views.detalle, name="detalle"),
    path("<int:pk>/anular/", views.anular, name="anular"),
    path("<int:pk>/pago/", views.registrar_pago, name="pago"),
]
