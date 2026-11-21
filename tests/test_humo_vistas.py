"""Pruebas de humo: cada pantalla responde 200 para el rol autorizado con datos demo."""

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.cuentas.models import Usuario
from apps.facturacion.models import Factura
from apps.reservas.models import Estancia, Reserva


class HumoVistasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", password="Demo#2026x", stdout=open("nul" if __import__("os").name == "nt" else "/dev/null", "w"))

    def revisar(self, username, urls):
        self.client.force_login(Usuario.objects.get(username=username))
        for url in urls:
            with self.subTest(usuario=username, url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_recepcion(self):
        r = Reserva.objects.first()
        e = Estancia.objects.filter(estado="EN_CURSO").first()
        self.revisar("recepcion", [
            reverse("cuentas:panel"), reverse("reservas:disponibilidad") + "?fecha_entrada=2030-01-01&fecha_salida=2030-01-03&num_personas=1",
            reverse("reservas:lista"), reverse("reservas:nueva"), reverse("reservas:detalle", args=[r.pk]),
            reverse("reservas:estancias"), reverse("reservas:checkout", args=[e.pk]),
            reverse("huespedes:lista"), reverse("huespedes:nuevo"), reverse("huespedes:detalle", args=[r.huesped_id]),
            reverse("habitaciones:tablero"),
        ])

    def test_caja(self):
        f = Factura.objects.first()
        self.revisar("caja", [
            reverse("cuentas:panel"), reverse("facturacion:pendientes"), reverse("facturacion:lista"),
            reverse("facturacion:detalle", args=[f.pk]),
        ])

    def test_admin(self):
        self.revisar("admin", [
            reverse("cuentas:panel"), reverse("cuentas:usuarios"), reverse("cuentas:usuario_nuevo"),
            reverse("habitaciones:lista"), reverse("habitaciones:tipos"), reverse("habitaciones:nueva"),
            reverse("habitaciones:tablero"), reverse("reportes:indice"), reverse("reportes:ocupacion"),
            reverse("reportes:ingresos"), reverse("reservas:lista"), reverse("facturacion:lista"),
        ])
