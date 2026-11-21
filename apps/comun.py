"""Utilidades compartidas entre aplicaciones."""

from datetime import date, datetime, time, timedelta

from django.utils import timezone


def rango_fechas(desde: date | None, hasta: date | None) -> tuple[datetime | None, datetime | None]:
    """Convierte fechas locales en un rango [inicio, fin) de datetimes con zona horaria.

    Se usa en lugar de ``campo__date`` porque en MySQL esa conversión depende de
    que las tablas de zonas horarias del servidor estén cargadas.
    """
    inicio = timezone.make_aware(datetime.combine(desde, time.min)) if desde else None
    fin = timezone.make_aware(datetime.combine(hasta + timedelta(days=1), time.min)) if hasta else None
    return inicio, fin


def filtrar_por_fecha(qs, campo: str, desde: date | None, hasta: date | None):
    inicio, fin = rango_fechas(desde, hasta)
    if inicio:
        qs = qs.filter(**{f"{campo}__gte": inicio})
    if fin:
        qs = qs.filter(**{f"{campo}__lt": fin})
    return qs
