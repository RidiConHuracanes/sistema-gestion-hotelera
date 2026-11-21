from django.urls import path

from . import views

app_name = "habitaciones"

urlpatterns = [
    path("", views.HabitacionListView.as_view(), name="lista"),
    path("nueva/", views.HabitacionCreateView.as_view(), name="nueva"),
    path("<int:pk>/editar/", views.HabitacionUpdateView.as_view(), name="editar"),
    path("<int:pk>/estado/", views.cambiar_estado, name="cambiar_estado"),
    path("tablero/", views.TableroView.as_view(), name="tablero"),
    path("tipos/", views.TipoListView.as_view(), name="tipos"),
    path("tipos/nuevo/", views.TipoCreateView.as_view(), name="tipo_nuevo"),
    path("tipos/<int:pk>/editar/", views.TipoUpdateView.as_view(), name="tipo_editar"),
]
