from django.urls import path

from . import views

app_name = "reservas"

urlpatterns = [
    path("", views.ReservaListView.as_view(), name="lista"),
    path("disponibilidad/", views.disponibilidad, name="disponibilidad"),
    path("nueva/", views.reserva_crear, name="nueva"),
    path("<int:pk>/", views.reserva_detalle, name="detalle"),
    path("<int:pk>/editar/", views.reserva_editar, name="editar"),
    path("<int:pk>/cancelar/", views.reserva_cancelar, name="cancelar"),
    path("<int:pk>/confirmar/", views.reserva_confirmar, name="confirmar"),
    path("<int:pk>/checkin/", views.checkin, name="checkin"),
    path("estancias/", views.estancias, name="estancias"),
    path("estancias/<int:pk>/checkout/", views.checkout, name="checkout"),
]
