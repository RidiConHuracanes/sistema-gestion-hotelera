"""Matriz de control de acceso basado en roles (RBAC).

Es la única fuente de verdad sobre qué rol puede ejecutar qué acción.
Las vistas la consultan en cada petición, por lo que un cambio de rol se
aplica de inmediato (HU-12).
"""

from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import PermissionDenied

from .models import Rol

REC = Rol.RECEPCIONISTA
CAJA = Rol.CAJA
ADM = Rol.ADMINISTRADOR

PERMISOS: dict[str, set[str]] = {
    # Huéspedes (HU-02)
    "huespedes.gestionar": {REC},
    # Disponibilidad (HU-03)
    "reservas.disponibilidad": {REC, ADM},
    # Reservas (HU-04, HU-05)
    "reservas.ver": {REC, ADM},
    "reservas.gestionar": {REC},
    # Estancias (HU-06, HU-07)
    "estancias.checkin": {REC},
    "estancias.checkout": {REC},
    # Estado operativo de habitaciones (limpieza -> disponible)
    "habitaciones.tablero": {REC, ADM},
    # Inventario y tarifas (HU-10)
    "habitaciones.gestionar": {ADM},
    # Facturación (HU-08, HU-09)
    "facturas.emitir": {CAJA},
    "facturas.ver": {CAJA, ADM},
    "facturas.anular": {CAJA, ADM},
    # Reportes (HU-11)
    "reportes.ver": {ADM},
    # Usuarios (HU-12)
    "usuarios.gestionar": {ADM},
}


def rol_autorizado(nombre_rol: str | None, accion: str) -> bool:
    if accion not in PERMISOS:
        raise KeyError(f"Acción no registrada en la matriz de permisos: {accion}")
    return nombre_rol in PERMISOS[accion]


class PermisoRequeridoMixin(AccessMixin):
    """Mixin para vistas basadas en clase: exige sesión y permiso de rol."""

    permiso: str = ""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.tiene_permiso(self.permiso):
            raise PermissionDenied("Su rol no tiene acceso a este módulo.")
        return super().dispatch(request, *args, **kwargs)


def permiso_requerido(accion: str):
    """Decorador equivalente para vistas basadas en función."""
    from functools import wraps

    from django.contrib.auth.views import redirect_to_login

    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not request.user.tiene_permiso(accion):
                raise PermissionDenied("Su rol no tiene acceso a este módulo.")
            return vista(request, *args, **kwargs)

        return envoltura

    return decorador
