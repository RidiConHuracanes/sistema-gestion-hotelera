"""Cálculo de reportes de ocupación e ingresos (CU-11)."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from apps.comun import filtrar_por_fecha, rango_fechas
from apps.facturacion.models import Factura
from apps.habitaciones.models import Habitacion
from apps.reservas.models import Estancia


def _dias(desde: date, hasta: date) -> list[date]:
    return [desde + timedelta(days=i) for i in range((hasta - desde).days + 1)]


@dataclass
class ReporteOcupacion:
    desde: date
    hasta: date
    habitaciones: int
    noches_disponibles: int
    noches_ocupadas: int
    por_dia: list[tuple[date, int, float]] = field(default_factory=list)
    por_tipo: list[tuple[str, int, int, float]] = field(default_factory=list)

    @property
    def porcentaje(self) -> float:
        return round(100 * self.noches_ocupadas / self.noches_disponibles, 2) if self.noches_disponibles else 0.0


def _noches_estancia(est: Estancia, hoy: date) -> tuple[date, date]:
    """Rango [inicio, fin) de noches ocupadas por una estancia."""
    inicio = timezone.localtime(est.checkin_real).date()
    if est.checkout_real:
        fin = timezone.localtime(est.checkout_real).date()
    else:
        fin = hoy + timedelta(days=1)  # en curso: ocupa la noche de hoy
    return inicio, max(fin, inicio + timedelta(days=1))


def reporte_ocupacion(desde: date, hasta: date) -> ReporteOcupacion:
    """Porcentaje de noches ocupadas frente a noches disponibles.

    Noches disponibles = habitaciones activas × días del período.
    Noches ocupadas    = noches reales de estancias (check-in → check-out).
    """
    dias = _dias(desde, hasta)
    habitaciones = list(Habitacion.objects.filter(activa=True).select_related("tipo"))
    n_hab = len(habitaciones)
    hab_por_tipo: dict[str, int] = defaultdict(int)
    for h in habitaciones:
        hab_por_tipo[h.tipo.nombre] += 1

    _, fin_rango = rango_fechas(None, hasta)
    inicio_rango, _ = rango_fechas(desde, None)
    estancias = (
        Estancia.objects.filter(checkin_real__lt=fin_rango)
        .filter(Q(checkout_real__isnull=True) | Q(checkout_real__gte=inicio_rango))
        .select_related("reserva__habitacion__tipo")
    )
    hoy = timezone.localdate()
    ocupadas_por_dia: dict[date, int] = defaultdict(int)
    ocupadas_por_tipo: dict[str, int] = defaultdict(int)
    for est in estancias:
        ini, fin = _noches_estancia(est, hoy)
        tipo = est.reserva.habitacion.tipo.nombre
        d = max(ini, desde)
        while d < fin and d <= hasta:
            ocupadas_por_dia[d] += 1
            ocupadas_por_tipo[tipo] += 1
            d += timedelta(days=1)

    total_ocupadas = sum(ocupadas_por_dia.values())
    rep = ReporteOcupacion(desde, hasta, n_hab, n_hab * len(dias), total_ocupadas)
    rep.por_dia = [(d, ocupadas_por_dia[d], round(100 * ocupadas_por_dia[d] / n_hab, 1) if n_hab else 0.0) for d in dias]
    rep.por_tipo = [
        (t, n, ocupadas_por_tipo[t], round(100 * ocupadas_por_tipo[t] / (n * len(dias)), 1) if n else 0.0)
        for t, n in sorted(hab_por_tipo.items())
    ]
    return rep


@dataclass
class ReporteIngresos:
    desde: date
    hasta: date
    facturas: list
    subtotal: Decimal
    impuesto: Decimal
    total: Decimal
    anuladas: int
    pendientes_cobro: int
    por_metodo: list[tuple[str, int, Decimal]]
    por_dia: list[tuple[date, Decimal]]


def reporte_ingresos(desde: date, hasta: date) -> ReporteIngresos:
    """Suma de facturas PAGADAS del período; las anuladas se excluyen (HU-09, HU-11)."""
    base = filtrar_por_fecha(Factura.objects.all(), "fecha_emision", desde, hasta)
    pagadas = list(base.filter(estado=Factura.Estado.PAGADA).select_related("estancia__reserva__huesped").order_by("fecha_emision"))
    cero = Decimal("0.00")
    metodo: dict[str, list] = {m: [0, cero] for m in Factura.MetodoPago.values}
    dia: dict[date, Decimal] = defaultdict(lambda: cero)
    for f in pagadas:
        metodo[f.metodo_pago][0] += 1
        metodo[f.metodo_pago][1] += f.total
        dia[timezone.localtime(f.fecha_emision).date()] += f.total
    return ReporteIngresos(
        desde=desde, hasta=hasta, facturas=pagadas,
        subtotal=sum((f.subtotal for f in pagadas), cero),
        impuesto=sum((f.impuesto for f in pagadas), cero),
        total=sum((f.total for f in pagadas), cero),
        anuladas=base.filter(estado=Factura.Estado.ANULADA).count(),
        pendientes_cobro=base.filter(estado=Factura.Estado.EMITIDA).count(),
        por_metodo=[(Factura.MetodoPago(m).label, n, t) for m, (n, t) in metodo.items()],
        por_dia=[(d, dia[d]) for d in _dias(desde, hasta)],
    )
