from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from apps.cuentas.permisos import PermisoRequeridoMixin, permiso_requerido
from apps.habitaciones.models import Habitacion

from . import services
from .forms import DisponibilidadForm, MotivoForm, ReservaForm
from .models import Estancia, Reserva


def _errores(form, error: ValidationError):
    for msg in error.messages:
        form.add_error(None, msg)


@permiso_requerido("reservas.disponibilidad")
def disponibilidad(request):
    """CU-03. Consulta de habitaciones libres en tiempo real."""
    form = DisponibilidadForm(request.GET or None)
    resultados = None
    if form.is_valid():
        d = form.cleaned_data
        noches = (d["fecha_salida"] - d["fecha_entrada"]).days
        resultados = [
            (h, h.tipo.tarifa_noche * noches)
            for h in Habitacion.objects.disponibles(d["fecha_entrada"], d["fecha_salida"], d["num_personas"], d["tipo"])
        ]
    return render(request, "reservas/disponibilidad.html", {
        "form": form, "resultados": resultados,
        "puede_reservar": request.user.tiene_permiso("reservas.gestionar"),
    })


class ReservaListView(PermisoRequeridoMixin, ListView):
    permiso = "reservas.ver"
    model = Reserva
    template_name = "reservas/lista.html"
    paginate_by = 25

    def get_queryset(self):
        qs = Reserva.objects.select_related("huesped", "habitacion__tipo")
        q = self.request.GET.get("q", "").strip()
        estado = self.request.GET.get("estado", "")
        if q:
            qs = qs.filter(
                Q(codigo__icontains=q) | Q(huesped__nombres__icontains=q)
                | Q(huesped__apellidos__icontains=q) | Q(huesped__documento_identificacion__icontains=q)
                | Q(habitacion__numero=q)
            )
        if estado:
            qs = qs.filter(estado=estado)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["estados"] = Reserva.Estado.choices
        ctx["puede_reservar"] = self.request.user.tiene_permiso("reservas.gestionar")
        return ctx


@permiso_requerido("reservas.ver")
def reserva_detalle(request, pk):
    reserva = get_object_or_404(Reserva.objects.select_related("huesped", "habitacion__tipo", "usuario"), pk=pk)
    return render(request, "reservas/detalle.html", {
        "reserva": reserva,
        "estancia": getattr(reserva, "estancia", None),
        "puede_gestionar": request.user.tiene_permiso("reservas.gestionar"),
        "motivo_form": MotivoForm(),
    })


@permiso_requerido("reservas.gestionar")
def reserva_crear(request):
    """CU-04 (incluye CU-02 y CU-03)."""
    form = ReservaForm(request.POST or None, initial=request.GET.dict())
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            reserva = services.crear_reserva(
                usuario=request.user, huesped=d["huesped"], habitacion=d["habitacion"],
                fecha_entrada=d["fecha_entrada"], fecha_salida=d["fecha_salida"],
                num_personas=d["num_personas"], observaciones=d["observaciones"], confirmar=d["confirmar"],
            )
        except ValidationError as e:
            _errores(form, e)
        else:
            messages.success(request, f"Reserva {reserva.codigo} creada ({reserva.get_estado_display()}).")
            return redirect("reservas:detalle", reserva.pk)
    return render(request, "reservas/form.html", {"form": form, "titulo": "Nueva reserva"})


@permiso_requerido("reservas.gestionar")
def reserva_editar(request, pk):
    """CU-05. Modificar fechas, habitación o número de personas."""
    reserva = get_object_or_404(Reserva, pk=pk)
    if not reserva.es_modificable:
        messages.error(request, "Esta reserva ya no puede modificarse.")
        return redirect("reservas:detalle", pk)
    form = ReservaForm(request.POST or None, instance=reserva)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            services.modificar_reserva(
                Reserva.objects.get(pk=pk), usuario=request.user, habitacion=d["habitacion"],
                fecha_entrada=d["fecha_entrada"], fecha_salida=d["fecha_salida"],
                num_personas=d["num_personas"], observaciones=d["observaciones"],
            )
        except ValidationError as e:
            _errores(form, e)
        else:
            messages.success(request, "Reserva modificada; disponibilidad revalidada.")
            return redirect("reservas:detalle", pk)
    return render(request, "reservas/form.html", {"form": form, "titulo": f"Modificar reserva {reserva.codigo}"})


@require_POST
@permiso_requerido("reservas.gestionar")
def reserva_cancelar(request, pk):
    reserva = get_object_or_404(Reserva, pk=pk)
    form = MotivoForm(request.POST)
    motivo = form.cleaned_data["motivo"] if form.is_valid() else ""
    try:
        services.cancelar_reserva(reserva, usuario=request.user, motivo=motivo)
        messages.success(request, f"Reserva {reserva.codigo} cancelada. La habitación quedó libre.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect("reservas:detalle", pk)


@require_POST
@permiso_requerido("reservas.gestionar")
def reserva_confirmar(request, pk):
    reserva = get_object_or_404(Reserva, pk=pk)
    try:
        services.confirmar_reserva(reserva, usuario=request.user)
        messages.success(request, f"Reserva {reserva.codigo} confirmada.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect("reservas:detalle", pk)


@permiso_requerido("estancias.checkin")
def estancias(request):
    hoy = timezone.localdate()
    return render(request, "reservas/estancias.html", {
        "llegadas": Reserva.objects.filter(
            estado=Reserva.Estado.CONFIRMADA, estancia__isnull=True, fecha_entrada__lte=hoy, fecha_salida__gt=hoy
        ).select_related("huesped", "habitacion"),
        "en_curso": Estancia.objects.filter(estado=Estancia.Estado.EN_CURSO).select_related(
            "reserva__huesped", "reserva__habitacion"
        ),
        "hoy": hoy,
    })


@require_POST
@permiso_requerido("estancias.checkin")
def checkin(request, pk):
    """CU-06."""
    reserva = get_object_or_404(Reserva, pk=pk)
    try:
        services.registrar_checkin(reserva, usuario=request.user)
        messages.success(request, f"Check-in registrado. Habitación {reserva.habitacion.numero} ocupada.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    siguiente = request.POST.get("next", "")
    if siguiente and url_has_allowed_host_and_scheme(siguiente, allowed_hosts={request.get_host()}):
        return redirect(siguiente)
    return redirect("reservas:estancias")


@permiso_requerido("estancias.checkout")
def checkout(request, pk):
    """CU-07. GET muestra la cuenta preliminar; POST registra la salida."""
    estancia = get_object_or_404(Estancia.objects.select_related("reserva__huesped", "reserva__habitacion"), pk=pk)
    if request.method == "POST":
        try:
            resumen = services.registrar_checkout(estancia, usuario=request.user)
        except ValidationError as e:
            messages.error(request, e.messages[0])
            return redirect("reservas:estancias")
        estancia.refresh_from_db()
        messages.success(request, "Check-out registrado. La cuenta pasó a caja para facturación.")
        return render(request, "reservas/checkout.html", {"estancia": estancia, "resumen": resumen, "finalizado": True})
    if estancia.estado == Estancia.Estado.FINALIZADA:
        messages.warning(request, "Esta estancia ya fue finalizada.")
    return render(request, "reservas/checkout.html", {
        "estancia": estancia, "resumen": services.calcular_resumen(estancia),
        "finalizado": estancia.estado == Estancia.Estado.FINALIZADA,
    })
