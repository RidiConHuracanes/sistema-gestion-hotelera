"""HU-10 Habitaciones y tarifas · HU-11 Reportes."""

from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.facturacion import services as caja
from apps.habitaciones.models import Habitacion
from apps.reportes.services import reporte_ingresos, reporte_ocupacion
from apps.reservas import services
from apps.reservas.models import Estancia

from .base import BaseHotelTest


class HU10HabitacionesTests(BaseHotelTest):
    def setUp(self):
        self.client.force_login(self.admin)

    def test_numero_unico(self):
        r = self.client.post(reverse("habitaciones:nueva"), {
            "numero": "101", "piso": 1, "tipo": self.sencilla.pk, "estado": "DISPONIBLE", "activa": "on",
        })
        self.assertTrue(r.context["form"].errors.get("numero"))

    def test_crear_habitacion_con_tipo(self):
        self.client.post(reverse("habitaciones:nueva"), {
            "numero": "201", "piso": 2, "tipo": self.doble.pk, "estado": "DISPONIBLE", "activa": "on",
        })
        h = Habitacion.objects.get(numero="201")
        self.assertEqual(h.tipo.capacidad, 2)

    def test_mantenimiento_excluye_de_disponibilidad(self):
        self.client.post(reverse("habitaciones:cambiar_estado", args=[self.h101.pk]), {"estado": "MANTENIMIENTO"})
        self.h101.refresh_from_db()
        self.assertEqual(self.h101.estado, Habitacion.Estado.MANTENIMIENTO)
        self.assertNotIn(self.h101, Habitacion.objects.disponibles(self.dias(1), self.dias(2)))

    def test_transicion_invalida(self):
        with self.assertRaises(ValidationError):
            self.h101.cambiar_estado(Habitacion.Estado.OCUPADA)
            self.h101.cambiar_estado(Habitacion.Estado.DISPONIBLE)

    def test_recepcion_no_gestiona_inventario_ni_mantenimiento(self):
        self.client.force_login(self.recep)
        self.assertEqual(self.client.get(reverse("habitaciones:nueva")).status_code, 403)
        self.client.post(reverse("habitaciones:cambiar_estado", args=[self.h101.pk]), {"estado": "MANTENIMIENTO"})
        self.h101.refresh_from_db()
        self.assertEqual(self.h101.estado, Habitacion.Estado.DISPONIBLE)

    def test_recepcion_marca_habitacion_lista_tras_limpieza(self):
        self.h101.cambiar_estado(Habitacion.Estado.LIMPIEZA)
        self.client.force_login(self.recep)
        self.client.post(reverse("habitaciones:cambiar_estado", args=[self.h101.pk]), {"estado": "DISPONIBLE"})
        self.h101.refresh_from_db()
        self.assertEqual(self.h101.estado, Habitacion.Estado.DISPONIBLE)


class HU11ReportesTests(BaseHotelTest):
    def setUp(self):
        ahora = timezone.now()
        r = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                   fecha_entrada=self.hoy, fecha_salida=self.dias(1), num_personas=1)
        e = services.registrar_checkin(r, usuario=self.recep)
        # Simula una estancia de 2 noches que terminó hoy
        Estancia.objects.filter(pk=e.pk).update(checkin_real=ahora - timedelta(days=2))
        services.registrar_checkout(Estancia.objects.get(pk=e.pk), usuario=self.recep)
        self.f1 = caja.emitir_factura(Estancia.objects.get(pk=e.pk), usuario=self.caja, metodo_pago="EFECTIVO")

    def test_ocupacion_porcentaje(self):
        rep = reporte_ocupacion(self.dias(-2), self.dias(-1))
        # 2 habitaciones × 2 días = 4 noches disponibles; 2 ocupadas
        self.assertEqual(rep.noches_disponibles, 4)
        self.assertEqual(rep.noches_ocupadas, 2)
        self.assertEqual(rep.porcentaje, 50.0)

    def test_ingresos_suma_pagadas_y_excluye_anuladas(self):
        rep = reporte_ingresos(self.hoy, self.hoy)
        self.assertEqual(rep.total, Decimal("672.00"))  # 2 × 300 + 12 %
        caja.anular_factura(self.f1, usuario=self.admin, motivo="x")
        rep = reporte_ingresos(self.hoy, self.hoy)
        self.assertEqual(rep.total, Decimal("0.00"))
        self.assertEqual(rep.anuladas, 1)

    def test_solo_administrador(self):
        for u in (self.recep, self.caja):
            self.client.force_login(u)
            self.assertEqual(self.client.get(reverse("reportes:ocupacion")).status_code, 403)

    def test_exportar_csv(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("reportes:ingresos"), {
            "desde": self.hoy.isoformat(), "hasta": self.hoy.isoformat(), "formato": "csv"})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn(self.f1.numero_factura, r.content.decode("utf-8-sig"))
        r = self.client.get(reverse("reportes:ocupacion"), {
            "desde": self.hoy.isoformat(), "hasta": self.hoy.isoformat()})
        self.assertContains(r, "Imprimir")
