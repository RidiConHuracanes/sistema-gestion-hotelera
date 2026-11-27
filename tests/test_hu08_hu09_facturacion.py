"""HU-08 Emitir factura · HU-09 Consultar / anular factura."""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.urls import reverse

from apps.facturacion import services as caja
from apps.facturacion.forms import PagoTarjetaForm
from apps.facturacion.models import Factura, PagoTarjeta
from apps.reservas import services
from apps.reservas.models import Estancia

from .base import BaseHotelTest


def voucher(monto, prefijo="tarjeta-", **cambios):
    """Datos de un voucher POS de prueba (inventados)."""
    datos = {"procesador": "BAC Credomatic", "marca": "VISA", "tipo": "CREDITO", "ultimos_digitos": "1234",
             "numero_autorizacion": "A1B2C3", "referencia": "12345678", "terminal_id": "10000001",
             "monto": str(monto), "fecha_transaccion": "2026-11-03T19:44"}
    datos.update(cambios)
    return {f"{prefijo}{k}": v for k, v in datos.items()}


class FacturaBase(BaseHotelTest):
    def setUp(self):
        r = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h101,
                                   fecha_entrada=self.hoy, fecha_salida=self.dias(1), num_personas=1)
        e = services.registrar_checkin(r, usuario=self.recep)
        services.registrar_checkout(e, usuario=self.recep)
        self.estancia = Estancia.objects.get(pk=e.pk)


class HU08EmitirFacturaTests(FacturaBase):
    def test_factura_con_detalle_subtotal_impuesto_total(self):
        f = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="EFECTIVO",
                                cargos_adicionales=[("Lavandería", 2, Decimal("25.00"))])
        self.assertEqual(f.detalles.count(), 2)
        self.assertEqual(f.subtotal, Decimal("350.00"))
        self.assertEqual(f.impuesto, Decimal("42.00"))
        self.assertEqual(f.total, Decimal("392.00"))
        self.assertEqual(f.estado, Factura.Estado.PAGADA)
        self.assertEqual(f.nombre_cliente, "Ana López")

    def test_numero_correlativo_unico(self):
        f1 = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="EFECTIVO")
        caja.anular_factura(f1, usuario=self.caja, motivo="Error")
        f2 = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="TRANSFERENCIA")
        self.assertEqual(f1.numero_factura, "F-00000001")
        self.assertEqual(f2.numero_factura, "F-00000002")

    def test_metodos_de_pago(self):
        self.assertEqual(set(Factura.MetodoPago.values), {"EFECTIVO", "TARJETA", "TRANSFERENCIA"})
        with self.assertRaises(ValidationError):
            caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="BITCOIN")

    def test_una_sola_factura_vigente_por_estancia(self):
        caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="EFECTIVO")
        with self.assertRaisesMessage(ValidationError, "ya tiene una factura vigente"):
            caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="EFECTIVO")

    def test_no_factura_estancia_en_curso(self):
        r = services.crear_reserva(usuario=self.recep, huesped=self.huesped, habitacion=self.h102,
                                   fecha_entrada=self.hoy, fecha_salida=self.dias(1), num_personas=1)
        e = services.registrar_checkin(r, usuario=self.recep)
        with self.assertRaises(ValidationError):
            caja.emitir_factura(e, usuario=self.caja, metodo_pago="EFECTIVO")

    def test_vista_emitir_e_imprimir(self):
        self.client.force_login(self.caja)
        self.assertContains(self.client.get(reverse("facturacion:pendientes")), self.estancia.reserva.codigo)
        datos = {"nit_cliente": "1234567-8", "nombre_cliente": "Empresa S.A.", "metodo_pago": "TARJETA", "cobrar": "on",
                 "cargo-TOTAL_FORMS": "3", "cargo-INITIAL_FORMS": "0", "cargo-MIN_NUM_FORMS": "0", "cargo-MAX_NUM_FORMS": "10",
                 "cargo-0-concepto": "Minibar", "cargo-0-cantidad": "1", "cargo-0-precio_unitario": "40",
                 **voucher("380.80")}
        r = self.client.post(reverse("facturacion:emitir", args=[self.estancia.pk]), datos)
        f = Factura.objects.get()
        self.assertRedirects(r, reverse("facturacion:detalle", args=[f.pk]))
        self.assertEqual(f.subtotal, Decimal("340.00"))
        self.assertContains(self.client.get(reverse("facturacion:detalle", args=[f.pk])), "window.print()")
        # Ya no aparece como pendiente
        self.assertNotContains(self.client.get(reverse("facturacion:pendientes")), self.estancia.reserva.codigo)


class HU09ConsultarAnularTests(FacturaBase):
    def setUp(self):
        super().setUp()
        self.factura = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="EFECTIVO")

    def test_buscar_por_numero_huesped_y_fecha(self):
        self.client.force_login(self.caja)
        for params in ({"q": "F-00000001"}, {"q": "López"},
                       {"desde": self.hoy.isoformat(), "hasta": self.hoy.isoformat()}):
            r = self.client.get(reverse("facturacion:lista"), params)
            self.assertIn(self.factura, r.context["page_obj"].object_list, params)
        r = self.client.get(reverse("facturacion:lista"), {"desde": self.dias(1).isoformat()})
        self.assertNotIn(self.factura, r.context["page_obj"].object_list)

    def test_anular_requiere_confirmacion_y_registra_usuario(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("facturacion:anular", args=[self.factura.pk]), {"motivo": "Error en NIT"})
        self.factura.refresh_from_db()
        self.assertEqual(self.factura.estado, Factura.Estado.PAGADA)  # sin confirmar no anula
        self.client.post(reverse("facturacion:anular", args=[self.factura.pk]), {"motivo": "Error en NIT", "confirmar": "on"})
        self.factura.refresh_from_db()
        self.assertEqual(self.factura.estado, Factura.Estado.ANULADA)
        self.assertEqual(self.factura.anulada_por, self.admin)
        self.assertIsNotNone(self.factura.fecha_anulacion)

    def test_factura_anulada_no_se_elimina(self):
        caja.anular_factura(self.factura, usuario=self.caja, motivo="x")
        with self.assertRaises(ProtectedError):
            self.factura.delete()
        self.assertTrue(Factura.objects.filter(pk=self.factura.pk).exists())

    def test_recepcion_no_puede_anular(self):
        self.client.force_login(self.recep)
        r = self.client.post(reverse("facturacion:anular", args=[self.factura.pk]), {"motivo": "x", "confirmar": "on"})
        self.assertEqual(r.status_code, 403)


class HU08PagoConTarjetaTests(FacturaBase):
    """Datos del voucher del POS cuando se cobra con tarjeta."""

    def datos(self, monto="336.00", **cambios):
        d = voucher(monto, prefijo="", **cambios)
        d["monto"] = Decimal(d["monto"])
        return d

    def test_tarjeta_guarda_voucher_y_monto_igual_al_total(self):
        f = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="TARJETA", datos_tarjeta=self.datos())
        p = f.pago_tarjeta
        self.assertEqual((p.ultimos_digitos, p.numero_autorizacion, p.monto), ("1234", "A1B2C3", f.total))
        self.assertEqual(p.registrado_por, self.caja)
        self.assertEqual(p.tarjeta_enmascarada, "**** **** **** 1234")

    def test_tarjeta_sin_voucher_no_emite_ni_consume_numero(self):
        with self.assertRaisesMessage(ValidationError, "datos del voucher"):
            caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="TARJETA")
        self.assertFalse(Factura.objects.exists())
        f = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="EFECTIVO")
        self.assertEqual(f.numero_factura, "F-00000001")  # la transacción se revirtió completa

    def test_monto_del_voucher_distinto_al_total_se_rechaza(self):
        with self.assertRaisesMessage(ValidationError, "no coincide con el total"):
            caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="TARJETA",
                                datos_tarjeta=self.datos(monto="300.00"))
        self.assertFalse(Factura.objects.exists())

    def test_efectivo_no_pide_ni_guarda_tarjeta(self):
        f = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="EFECTIVO")
        self.assertFalse(PagoTarjeta.objects.filter(factura=f).exists())

    def test_formulario_rechaza_numero_completo(self):
        form = PagoTarjetaForm(voucher("336.00", ultimos_digitos="4111111111111111"), prefix="tarjeta")
        self.assertFalse(form.is_valid())
        self.assertIn("últimos 4 dígitos", str(form.errors["ultimos_digitos"]))

    def test_vista_tarjeta_sin_voucher_muestra_error(self):
        self.client.force_login(self.caja)
        datos = {"nit_cliente": "CF", "nombre_cliente": "Ana López", "metodo_pago": "TARJETA", "cobrar": "on",
                 "cargo-TOTAL_FORMS": "0", "cargo-INITIAL_FORMS": "0", "cargo-MIN_NUM_FORMS": "0",
                 "cargo-MAX_NUM_FORMS": "10"}
        r = self.client.post(reverse("facturacion:emitir", args=[self.estancia.pk]), datos)
        self.assertContains(r, "Revise los datos del voucher")
        self.assertFalse(Factura.objects.exists())

    def test_detalle_muestra_voucher_enmascarado_y_busqueda_por_autorizacion(self):
        f = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="TARJETA", datos_tarjeta=self.datos())
        self.client.force_login(self.caja)
        r = self.client.get(reverse("facturacion:detalle", args=[f.pk]))
        self.assertContains(r, "**** **** **** 1234")
        self.assertContains(r, "A1B2C3")
        r = self.client.get(reverse("facturacion:lista"), {"q": "a1b2c3"})
        self.assertIn(f, r.context["page_obj"].object_list)

    def test_registrar_pago_posterior_con_tarjeta(self):
        f = caja.emitir_factura(self.estancia, usuario=self.caja, metodo_pago="TARJETA", cobrar=False)
        self.assertEqual(f.estado, Factura.Estado.EMITIDA)
        self.client.force_login(self.caja)
        self.client.post(reverse("facturacion:pago", args=[f.pk]), {"metodo_pago": "TARJETA"})
        f.refresh_from_db()
        self.assertEqual(f.estado, Factura.Estado.EMITIDA)  # sin voucher no se registra
        self.client.post(reverse("facturacion:pago", args=[f.pk]), {"metodo_pago": "TARJETA", **voucher(f.total)})
        f.refresh_from_db()
        self.assertEqual(f.estado, Factura.Estado.PAGADA)
        self.assertEqual(f.pago_tarjeta.monto, f.total)
