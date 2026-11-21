"""HU-03 Disponibilidad · HU-04 Crear reserva · HU-05 Modificar/cancelar."""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.habitaciones.models import Habitacion
from apps.reservas import services
from apps.reservas.models import Reserva

from .base import BaseHotelTest


class HU03DisponibilidadTests(BaseHotelTest):
    def reservar(self, hab, e, s, **kw):
        return services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=hab,
                                      fecha_entrada=self.dias(e), fecha_salida=self.dias(s), num_personas=1, **kw)

    def disponibles(self, e, s, personas=1, tipo=None):
        return set(Habitacion.objects.disponibles(self.dias(e), self.dias(s), personas, tipo))

    def test_excluye_reservas_traslapadas(self):
        self.reservar(self.h101, 2, 5)
        self.assertNotIn(self.h101, self.disponibles(3, 4))   # dentro
        self.assertNotIn(self.h101, self.disponibles(1, 3))   # cruza la entrada
        self.assertNotIn(self.h101, self.disponibles(4, 7))   # cruza la salida
        self.assertNotIn(self.h101, self.disponibles(1, 8))   # la contiene

    def test_rangos_contiguos_no_se_traslapan(self):
        self.reservar(self.h101, 2, 5)
        self.assertIn(self.h101, self.disponibles(5, 6))  # entra el día que el otro sale
        self.assertIn(self.h101, self.disponibles(0, 2))

    def test_reserva_cancelada_no_bloquea(self):
        r = self.reservar(self.h101, 2, 5)
        services.cancelar_reserva(r, usuario=self.recep)
        self.assertIn(self.h101, self.disponibles(2, 5))

    def test_reserva_pendiente_si_bloquea(self):
        self.reservar(self.h101, 2, 5, confirmar=False)
        self.assertNotIn(self.h101, self.disponibles(2, 5))

    def test_filtro_capacidad_y_tipo(self):
        self.assertEqual(self.disponibles(1, 2, personas=2), {self.h102})
        self.assertEqual(self.disponibles(1, 2, tipo=self.sencilla), {self.h101})

    def test_mantenimiento_excluido(self):
        self.h101.cambiar_estado(Habitacion.Estado.MANTENIMIENTO)
        self.assertNotIn(self.h101, self.disponibles(1, 2))

    def test_vista_muestra_tipo_capacidad_tarifa(self):
        self.client.force_login(self.recep)
        r = self.client.get(reverse("reservas:disponibilidad"), {
            "fecha_entrada": self.dias(1).isoformat(), "fecha_salida": self.dias(3).isoformat(), "num_personas": 1,
        })
        self.assertContains(r, "Sencilla")
        self.assertContains(r, "Q 300.00")
        self.assertContains(r, "Q 1,000.00")  # 2 noches doble


class HU04CrearReservaTests(BaseHotelTest):
    def test_calcula_total_genera_codigo_y_confirma(self):
        r = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h102,
                                   fecha_entrada=self.dias(1), fecha_salida=self.dias(4), num_personas=2)
        self.assertEqual(r.total_estimado, Decimal("1500.00"))
        self.assertEqual(r.estado, Reserva.Estado.CONFIRMADA)
        self.assertRegex(r.codigo, r"^R-\d{4}-[A-Z2-9]{5}$")

    def test_salida_posterior_a_entrada(self):
        with self.assertRaisesMessage(ValidationError, "posterior"):
            services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                   fecha_entrada=self.dias(3), fecha_salida=self.dias(3), num_personas=1)

    def test_no_permite_fecha_pasada(self):
        with self.assertRaises(ValidationError):
            services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                   fecha_entrada=self.dias(-1), fecha_salida=self.dias(1), num_personas=1)

    def test_evita_reservas_duplicadas(self):
        services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                               fecha_entrada=self.dias(1), fecha_salida=self.dias(3), num_personas=1)
        with self.assertRaisesMessage(ValidationError, "ya no está disponible"):
            services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                   fecha_entrada=self.dias(2), fecha_salida=self.dias(4), num_personas=1)
        self.assertEqual(Reserva.objects.count(), 1)

    def test_valida_capacidad(self):
        with self.assertRaisesMessage(ValidationError, "máximo 1"):
            services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                   fecha_entrada=self.dias(1), fecha_salida=self.dias(2), num_personas=2)

    def test_vista_crear_reserva(self):
        self.client.force_login(self.recep)
        r = self.client.post(reverse("reservas:nueva"), {
            "huesped": self.huesped.pk, "habitacion": self.h101.pk, "fecha_entrada": self.dias(1).isoformat(),
            "fecha_salida": self.dias(2).isoformat(), "num_personas": 1, "confirmar": "on",
        })
        reserva = Reserva.objects.get()
        self.assertRedirects(r, reverse("reservas:detalle", args=[reserva.pk]))

    def test_vista_muestra_error_si_ya_no_esta_disponible(self):
        services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                               fecha_entrada=self.dias(1), fecha_salida=self.dias(3), num_personas=1)
        self.client.force_login(self.recep)
        r = self.client.post(reverse("reservas:nueva"), {
            "huesped": self.huesped.pk, "habitacion": self.h101.pk, "fecha_entrada": self.dias(1).isoformat(),
            "fecha_salida": self.dias(2).isoformat(), "num_personas": 1,
        })
        self.assertContains(r, "ya no está disponible")


class HU05ModificarCancelarTests(BaseHotelTest):
    def setUp(self):
        self.reserva = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                              fecha_entrada=self.dias(1), fecha_salida=self.dias(3), num_personas=1)

    def test_modificar_revalida_disponibilidad(self):
        otra = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h102,
                                      fecha_entrada=self.dias(5), fecha_salida=self.dias(7), num_personas=1)
        with self.assertRaises(ValidationError):
            services.modificar_reserva(otra, usuario=self.recep, habitacion=self.h101, fecha_entrada=self.dias(2),
                                       fecha_salida=self.dias(4), num_personas=1)

    def test_modificar_su_propio_rango_no_choca_consigo_misma(self):
        r = services.modificar_reserva(self.reserva, usuario=self.recep, habitacion=self.h101,
                                       fecha_entrada=self.dias(1), fecha_salida=self.dias(4), num_personas=1)
        self.assertEqual(r.total_estimado, Decimal("900.00"))

    def test_cancelar_libera_y_conserva_registro(self):
        services.cancelar_reserva(self.reserva, usuario=self.recep, motivo="Cambio de planes")
        self.reserva.refresh_from_db()
        self.assertEqual(self.reserva.estado, Reserva.Estado.CANCELADA)
        self.assertEqual(self.reserva.cancelada_por, self.recep)
        self.assertIn(self.h101, Habitacion.objects.disponibles(self.dias(1), self.dias(3)))

    def test_solo_pendientes_o_confirmadas(self):
        services.cancelar_reserva(self.reserva, usuario=self.recep)
        with self.assertRaises(ValidationError):
            services.modificar_reserva(self.reserva, usuario=self.recep, habitacion=self.h101,
                                       fecha_entrada=self.dias(1), fecha_salida=self.dias(2), num_personas=1)
        with self.assertRaises(ValidationError):
            services.cancelar_reserva(self.reserva, usuario=self.recep)

    def test_cambio_de_tarifa_no_altera_reserva_confirmada(self):
        self.sencilla.tarifa_noche = Decimal("999.00")
        self.sencilla.save()
        self.reserva.refresh_from_db()
        self.assertEqual(self.reserva.tarifa_noche, Decimal("300.00"))
        r = services.modificar_reserva(self.reserva, usuario=self.recep, habitacion=self.h101,
                                       fecha_entrada=self.dias(1), fecha_salida=self.dias(2), num_personas=1)
        self.assertEqual(r.tarifa_noche, Decimal("300.00"))
