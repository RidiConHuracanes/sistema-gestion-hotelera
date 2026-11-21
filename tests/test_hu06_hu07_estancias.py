"""HU-06 Check-in · HU-07 Check-out."""

from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.habitaciones.models import Habitacion
from apps.reservas import services
from apps.reservas.models import Estancia, Reserva

from .base import BaseHotelTest


class EstanciaBase(BaseHotelTest):
    def setUp(self):
        self.reserva = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h102,
                                              fecha_entrada=self.hoy, fecha_salida=self.dias(2), num_personas=2)


class HU06CheckinTests(EstanciaBase):
    def test_checkin_abre_estancia_y_ocupa_habitacion(self):
        antes = timezone.now()
        e = services.registrar_checkin(self.reserva, usuario=self.recep)
        self.assertEqual(e.estado, Estancia.Estado.EN_CURSO)
        self.assertGreaterEqual(e.checkin_real, antes)
        self.h102.refresh_from_db()
        self.assertEqual(self.h102.estado, Habitacion.Estado.OCUPADA)

    def test_solo_reservas_confirmadas(self):
        pendiente = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                           fecha_entrada=self.hoy, fecha_salida=self.dias(1), num_personas=1,
                                           confirmar=False)
        with self.assertRaisesMessage(ValidationError, "Confirmadas"):
            services.registrar_checkin(pendiente, usuario=self.recep)

    def test_habitacion_no_lista_muestra_motivo(self):
        self.h102.cambiar_estado(Habitacion.Estado.LIMPIEZA)
        with self.assertRaisesMessage(ValidationError, "Limpieza"):
            services.registrar_checkin(self.reserva, usuario=self.recep)
        self.assertFalse(Estancia.objects.exists())

    def test_no_doble_checkin(self):
        services.registrar_checkin(self.reserva, usuario=self.recep)
        with self.assertRaises(ValidationError):
            services.registrar_checkin(self.reserva, usuario=self.recep)

    def test_no_checkin_antes_de_la_fecha(self):
        futura = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                        fecha_entrada=self.dias(3), fecha_salida=self.dias(4), num_personas=1)
        with self.assertRaisesMessage(ValidationError, "programado"):
            services.registrar_checkin(futura, usuario=self.recep)

    def test_vista_checkin(self):
        self.client.force_login(self.recep)
        self.client.post(reverse("reservas:checkin", args=[self.reserva.pk]))
        self.assertTrue(Estancia.objects.filter(reserva=self.reserva).exists())


class HU07CheckoutTests(EstanciaBase):
    def setUp(self):
        super().setUp()
        self.estancia = services.registrar_checkin(self.reserva, usuario=self.recep)

    def test_checkout_finaliza_y_pasa_a_limpieza(self):
        resumen = services.registrar_checkout(self.estancia, usuario=self.recep)
        self.estancia.refresh_from_db()
        self.h102.refresh_from_db()
        self.reserva.refresh_from_db()
        self.assertEqual(self.estancia.estado, Estancia.Estado.FINALIZADA)
        self.assertIsNotNone(self.estancia.checkout_real)
        self.assertEqual(self.h102.estado, Habitacion.Estado.LIMPIEZA)
        self.assertEqual(self.reserva.estado, Reserva.Estado.COMPLETADA)
        # Mismo día: se cobra mínimo 1 noche + 12 % de IVA
        self.assertEqual(resumen.noches, 1)
        self.assertEqual(resumen.subtotal, Decimal("500.00"))
        self.assertEqual(resumen.impuesto, Decimal("60.00"))
        self.assertEqual(resumen.total, Decimal("560.00"))

    def test_noches_reales(self):
        Estancia.objects.filter(pk=self.estancia.pk).update(checkin_real=timezone.now() - timedelta(days=3))
        self.estancia.refresh_from_db()
        self.assertEqual(services.registrar_checkout(self.estancia, usuario=self.recep).noches, 3)

    def test_no_checkout_de_estancia_finalizada(self):
        services.registrar_checkout(self.estancia, usuario=self.recep)
        with self.assertRaisesMessage(ValidationError, "ya fue finalizada"):
            services.registrar_checkout(self.estancia, usuario=self.recep)

    def test_vista_muestra_resumen(self):
        self.client.force_login(self.recep)
        r = self.client.get(reverse("reservas:checkout", args=[self.estancia.pk]))
        self.assertContains(r, "Impuesto")
        r = self.client.post(reverse("reservas:checkout", args=[self.estancia.pk]))
        self.assertContains(r, "Q 560.00")
