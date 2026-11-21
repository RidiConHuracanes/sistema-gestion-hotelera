from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.comun import filtrar_por_fecha
from apps.cuentas.permisos import permiso_requerido
from apps.reservas.models import Estancia
from apps.reservas.services import calcular_resumen

from . import services
from .forms import AnularFacturaForm, BusquedaFacturaForm, CargosFormSet, EmitirFacturaForm
from .models import Factura


@permiso_requerido("facturas.emitir")
def pendientes(request):
    """Cuentas que recepción pasó a caja tras el check-out."""
    estancias = Estancia.objects.pendientes_de_facturar().select_related(
        "reserva__huesped", "reserva__habitacion"
    ).order_by("-checkout_real")
    filas = [(e, calcular_resumen(e)) for e in estancias]
    return render(request, "facturacion/pendientes.html", {"filas": filas})


@permiso_requerido("facturas.emitir")
def emitir(request, estancia_pk):
    """CU-08."""
    estancia = get_object_or_404(Estancia.objects.select_related("reserva__huesped", "reserva__habitacion"), pk=estancia_pk)
    huesped = estancia.reserva.huesped
    form = EmitirFacturaForm(request.POST or None, initial={"nombre_cliente": huesped.nombre_completo})
    cargos = CargosFormSet(request.POST or None, prefix="cargo")
    if request.method == "POST" and form.is_valid() and cargos.is_valid():
        extras = [
            (c["concepto"], c.get("cantidad") or 1, c["precio_unitario"])
            for c in cargos.cleaned_data if c.get("concepto")
        ]
        try:
            factura = services.emitir_factura(
                estancia, usuario=request.user, metodo_pago=form.cleaned_data["metodo_pago"],
                nit_cliente=form.cleaned_data["nit_cliente"], nombre_cliente=form.cleaned_data["nombre_cliente"],
                cargos_adicionales=extras, cobrar=form.cleaned_data["cobrar"],
            )
        except ValidationError as e:
            for m in e.messages:
                form.add_error(None, m)
        else:
            messages.success(request, f"Factura {factura.numero_factura} emitida.")
            return redirect("facturacion:detalle", factura.pk)
    return render(request, "facturacion/emitir.html", {
        "estancia": estancia, "form": form, "cargos": cargos, "resumen": calcular_resumen(estancia),
    })


@permiso_requerido("facturas.ver")
def lista(request):
    """CU-09. Búsqueda por número, fecha o huésped."""
    form = BusquedaFacturaForm(request.GET or None)
    qs = Factura.objects.select_related("estancia__reserva__huesped", "usuario")
    if form.is_valid():
        d = form.cleaned_data
        if d["q"]:
            q = d["q"].strip()
            qs = qs.filter(
                Q(numero_factura__icontains=q) | Q(nombre_cliente__icontains=q) | Q(nit_cliente__iexact=q)
                | Q(estancia__reserva__huesped__nombres__icontains=q)
                | Q(estancia__reserva__huesped__apellidos__icontains=q)
                | Q(estancia__reserva__huesped__documento_identificacion__icontains=q)
            )
        qs = filtrar_por_fecha(qs, "fecha_emision", d["desde"], d["hasta"])
        if d["estado"]:
            qs = qs.filter(estado=d["estado"])
    pagina = Paginator(qs, 25).get_page(request.GET.get("page"))
    return render(request, "facturacion/lista.html", {"form": form, "page_obj": pagina})


@permiso_requerido("facturas.ver")
def detalle(request, pk):
    factura = get_object_or_404(
        Factura.objects.select_related("estancia__reserva__huesped", "estancia__reserva__habitacion", "usuario", "anulada_por"),
        pk=pk,
    )
    return render(request, "facturacion/detalle.html", {
        "factura": factura,
        "anular_form": AnularFacturaForm(),
        "puede_anular": request.user.tiene_permiso("facturas.anular"),
        "puede_cobrar": request.user.tiene_permiso("facturas.emitir"),
    })


@require_POST
@permiso_requerido("facturas.anular")
def anular(request, pk):
    factura = get_object_or_404(Factura, pk=pk)
    form = AnularFacturaForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Debe indicar el motivo y confirmar la anulación.")
        return redirect("facturacion:detalle", pk)
    try:
        services.anular_factura(factura, usuario=request.user, motivo=form.cleaned_data["motivo"])
        messages.success(request, f"Factura {factura.numero_factura} anulada.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect("facturacion:detalle", pk)


@require_POST
@permiso_requerido("facturas.emitir")
def registrar_pago(request, pk):
    factura = get_object_or_404(Factura, pk=pk)
    try:
        services.registrar_pago(factura, usuario=request.user, metodo_pago=request.POST.get("metodo_pago"))
        messages.success(request, "Pago registrado.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect("facturacion:detalle", pk)
