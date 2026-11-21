from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from apps.cuentas.permisos import PermisoRequeridoMixin, permiso_requerido

from .forms import HabitacionForm, TipoHabitacionForm
from .models import Habitacion, TipoHabitacion


class TipoListView(PermisoRequeridoMixin, ListView):
    permiso = "habitaciones.gestionar"
    model = TipoHabitacion
    template_name = "habitaciones/tipo_lista.html"


class TipoFormMixin(PermisoRequeridoMixin):
    permiso = "habitaciones.gestionar"
    model = TipoHabitacion
    form_class = TipoHabitacionForm
    template_name = "form.html"
    success_url = reverse_lazy("habitaciones:tipos")


class TipoCreateView(TipoFormMixin, CreateView):
    extra_context = {"titulo": "Nuevo tipo de habitación"}


class TipoUpdateView(TipoFormMixin, UpdateView):
    extra_context = {"titulo": "Editar tipo de habitación"}


class HabitacionListView(PermisoRequeridoMixin, ListView):
    permiso = "habitaciones.gestionar"
    model = Habitacion
    template_name = "habitaciones/habitacion_lista.html"

    def get_queryset(self):
        return Habitacion.objects.select_related("tipo")


class HabitacionFormMixin(PermisoRequeridoMixin):
    permiso = "habitaciones.gestionar"
    model = Habitacion
    form_class = HabitacionForm
    template_name = "form.html"
    success_url = reverse_lazy("habitaciones:lista")


class HabitacionCreateView(HabitacionFormMixin, CreateView):
    extra_context = {"titulo": "Nueva habitación"}


class HabitacionUpdateView(HabitacionFormMixin, UpdateView):
    extra_context = {"titulo": "Editar habitación"}


class TableroView(PermisoRequeridoMixin, TemplateView):
    """Vista operativa del estado físico de cada habitación."""

    permiso = "habitaciones.tablero"
    template_name = "habitaciones/tablero.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        pisos: dict[int, list] = {}
        for h in Habitacion.objects.filter(activa=True).select_related("tipo"):
            pisos.setdefault(h.piso, []).append(h)
        ctx["pisos"] = sorted(pisos.items())
        ctx["puede_mantenimiento"] = self.request.user.tiene_permiso("habitaciones.gestionar")
        return ctx


@require_POST
@permiso_requerido("habitaciones.tablero")
def cambiar_estado(request, pk):
    habitacion = get_object_or_404(Habitacion, pk=pk)
    nuevo = request.POST.get("estado")
    # Solo el administrador puede poner/quitar Mantenimiento.
    if Habitacion.Estado.MANTENIMIENTO in (nuevo, habitacion.estado) and not request.user.tiene_permiso(
        "habitaciones.gestionar"
    ):
        messages.error(request, "Solo el administrador puede gestionar el mantenimiento.")
        return redirect("habitaciones:tablero")
    if nuevo == Habitacion.Estado.OCUPADA:
        messages.error(request, "Una habitación solo pasa a Ocupada mediante el check-in.")
        return redirect("habitaciones:tablero")
    try:
        habitacion.cambiar_estado(nuevo)
        messages.success(request, f"{habitacion} ahora está {habitacion.get_estado_display()}.")
    except (ValidationError, ValueError) as e:
        messages.error(request, e.messages[0] if hasattr(e, "messages") else str(e))
    return redirect("habitaciones:tablero")
