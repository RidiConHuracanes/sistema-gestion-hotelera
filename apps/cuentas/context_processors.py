"""Construye el menú lateral según el rol del usuario autenticado."""

from django.conf import settings
from django.urls import reverse

MENU = [
    # (etiqueta, nombre de url, permiso, icono bootstrap)
    ("Panel", "cuentas:panel", None, "speedometer2"),
    ("Disponibilidad", "reservas:disponibilidad", "reservas.disponibilidad", "calendar-check"),
    ("Reservas", "reservas:lista", "reservas.ver", "journal-bookmark"),
    ("Estancias", "reservas:estancias", "estancias.checkin", "door-open"),
    ("Huéspedes", "huespedes:lista", "huespedes.gestionar", "people"),
    ("Tablero de habitaciones", "habitaciones:tablero", "habitaciones.tablero", "grid-3x3-gap"),
    ("Caja: por facturar", "facturacion:pendientes", "facturas.emitir", "cash-coin"),
    ("Facturas", "facturacion:lista", "facturas.ver", "receipt"),
    ("Habitaciones", "habitaciones:lista", "habitaciones.gestionar", "building"),
    ("Tipos y tarifas", "habitaciones:tipos", "habitaciones.gestionar", "tags"),
    ("Reportes", "reportes:indice", "reportes.ver", "bar-chart-line"),
    ("Usuarios", "cuentas:usuarios", "usuarios.gestionar", "person-gear"),
]


def menu(request):
    contexto = {
        "HOTEL_NOMBRE": settings.HOTEL_NOMBRE,
        "MONEDA": settings.HOTEL_MONEDA,
    }
    usuario = getattr(request, "user", None)
    if not usuario or not usuario.is_authenticated:
        return contexto
    items = [
        {"etiqueta": etiqueta, "href": reverse(url), "icono": icono, "activo": False}
        for etiqueta, url, permiso, icono in MENU
        if permiso is None or usuario.tiene_permiso(permiso)
    ]
    # Se marca activo solo el elemento cuyo prefijo de URL coincide más largo.
    candidatos = [i for i in items if request.path == i["href"] or (i["href"] != "/" and request.path.startswith(i["href"]))]
    if candidatos:
        max(candidatos, key=lambda i: len(i["href"]))["activo"] = True
    contexto["menu_items"] = items
    return contexto
