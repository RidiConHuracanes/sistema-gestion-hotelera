"""Datos de prueba compartidos (fixtures) para la suite de pruebas."""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from apps.cuentas.models import Rol, Usuario
from apps.habitaciones.models import Habitacion, TipoHabitacion
from apps.huespedes.models import Huesped

CLAVE = "ClaveSegura#2026"


class BaseHotelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        roles = {r.nombre: r for r in Rol.objects.all()}
        cls.admin = Usuario.objects.create_user("admin", "a@h.gt", CLAVE, nombre_completo="Admin", rol=roles[Rol.ADMINISTRADOR])
        cls.recep = Usuario.objects.create_user("recep", "r@h.gt", CLAVE, nombre_completo="Recep", rol=roles[Rol.RECEPCIONISTA])
        cls.caja = Usuario.objects.create_user("caja", "c@h.gt", CLAVE, nombre_completo="Caja", rol=roles[Rol.CAJA])

        cls.sencilla = TipoHabitacion.objects.create(nombre="Sencilla", capacidad=1, tarifa_noche=Decimal("300.00"))
        cls.doble = TipoHabitacion.objects.create(nombre="Doble", capacidad=2, tarifa_noche=Decimal("500.00"))
        cls.h101 = Habitacion.objects.create(numero="101", piso=1, tipo=cls.sencilla)
        cls.h102 = Habitacion.objects.create(numero="102", piso=1, tipo=cls.doble)
        cls.huesped = Huesped.objects.create(nombres="Ana", apellidos="López", documento_identificacion="1234567890101")

    @property
    def hoy(self):
        return timezone.localdate()

    def dias(self, n):
        return self.hoy + timedelta(days=n)
