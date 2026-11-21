from django.urls import path

from . import views

app_name = "huespedes"

urlpatterns = [
    path("", views.HuespedListView.as_view(), name="lista"),
    path("nuevo/", views.HuespedCreateView.as_view(), name="nuevo"),
    path("<int:pk>/", views.HuespedDetailView.as_view(), name="detalle"),
    path("<int:pk>/editar/", views.HuespedUpdateView.as_view(), name="editar"),
]
