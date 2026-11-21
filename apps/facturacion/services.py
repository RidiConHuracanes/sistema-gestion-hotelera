"""Reglas de negocio de facturación (CU-08, CU-09)."""

import logging
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.reservas.models import Estancia

from .models import DetalleFactura, Factura, Secuencia

log = logging.getLogger("sgh.facturacion")


def formatear_numero(n: int) -> str:
    return f"F-{n:08d}"


@transaction.atomic
def emitir_factura(estancia: Estancia, *, usuario, metodo_pago: str, nit_cliente: str = "CF",
                   nombre_cliente: str = "", cargos_adicionales=(), cobrar: bool = True) -> Factura:
    """Genera la factura de una estancia finalizada.

    ``cargos_adicionales`` es un iterable de tuplas (concepto, cantidad, precio_unitario).
    """
    # Bloquear la estancia serializa emisiones concurrentes sobre la misma estancia
    # y garantiza "una sola factura vigente por estancia".
    estancia = Estancia.objects.select_for_update().select_related("reserva__huesped", "reserva__habitacion__tipo").get(
        pk=estancia.pk
    )
    if estancia.estado != Estancia.Estado.FINALIZADA:
        raise ValidationError("Solo se facturan estancias con check-out registrado.")
    if estancia.facturas.exclude(estado=Factura.Estado.ANULADA).exists():
        raise ValidationError("Esta estancia ya tiene una factura vigente.")
    if metodo_pago not in Factura.MetodoPago.values:
        raise ValidationError("Método de pago no válido.")

    reserva = estancia.reserva
    factura = Factura.objects.create(
        numero_factura=formatear_numero(Secuencia.siguiente("factura")),
        estancia=estancia,
        usuario=usuario,
        metodo_pago=metodo_pago,
        nit_cliente=(nit_cliente or "CF").strip().upper(),
        nombre_cliente=nombre_cliente.strip() or reserva.huesped.nombre_completo,
        subtotal=Decimal("0"), impuesto=Decimal("0"), total=Decimal("0"),
        estado=Factura.Estado.PAGADA if cobrar else Factura.Estado.EMITIDA,
    )
    noches = estancia.noches()
    DetalleFactura.objects.create(
        factura=factura,
        concepto=f"Hospedaje hab. {reserva.habitacion.numero} ({reserva.habitacion.tipo.nombre}) – noches",
        cantidad=noches,
        precio_unitario=reserva.tarifa_noche,
    )
    for concepto, cantidad, precio in cargos_adicionales:
        DetalleFactura.objects.create(factura=factura, concepto=concepto, cantidad=cantidad, precio_unitario=precio)
    factura.calcular_totales()
    factura.save(update_fields=["subtotal", "impuesto", "total"])
    log.info("Factura %s emitida por %s (total %s)", factura.numero_factura, usuario.username, factura.total)
    return factura


@transaction.atomic
def registrar_pago(factura: Factura, *, usuario, metodo_pago: str | None = None) -> Factura:
    factura = Factura.objects.select_for_update().get(pk=factura.pk)
    if factura.estado != Factura.Estado.EMITIDA:
        raise ValidationError("Solo se registra el pago de facturas Emitidas.")
    if metodo_pago:
        factura.metodo_pago = metodo_pago
    factura.estado = Factura.Estado.PAGADA
    factura.save(update_fields=["estado", "metodo_pago"])
    return factura


@transaction.atomic
def anular_factura(factura: Factura, *, usuario, motivo: str) -> Factura:
    """CU-09. No elimina: marca Anulada y registra quién, cuándo y por qué."""
    factura = Factura.objects.select_for_update().get(pk=factura.pk)
    if factura.estado == Factura.Estado.ANULADA:
        raise ValidationError("La factura ya está anulada.")
    if not motivo or not motivo.strip():
        raise ValidationError("Debe indicar el motivo de la anulación.")
    factura.estado = Factura.Estado.ANULADA
    factura.anulada_por = usuario
    factura.fecha_anulacion = timezone.now()
    factura.motivo_anulacion = motivo.strip()
    factura.save()
    log.warning("Factura %s anulada por %s: %s", factura.numero_factura, usuario.username, motivo)
    return factura
