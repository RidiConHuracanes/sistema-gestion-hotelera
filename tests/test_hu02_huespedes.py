"""HU-02 Registrar huésped."""

from django.urls import reverse

from apps.huespedes.models import Huesped

from .base import BaseHotelTest


class HU02HuespedTests(BaseHotelTest):
    def setUp(self):
        self.client.force_login(self.recep)

    def test_campos_obligatorios(self):
        r = self.client.post(reverse("huespedes:nuevo"), {})
        errores = r.context["form"].errors
        for campo in ("nombres", "apellidos", "documento_identificacion"):
            self.assertIn(campo, errores)
        self.assertNotIn("telefono", errores)

    def test_registrar_huesped(self):
        r = self.client.post(reverse("huespedes:nuevo"), {
            "nombres": "Luis", "apellidos": "García", "documento_identificacion": "2222 33333 0101",
            "telefono": "5555-5555", "email": "luis@example.com",
        })
        h = Huesped.objects.get(nombres="Luis")
        self.assertRedirects(r, reverse("huespedes:detalle", args=[h.pk]))
        self.assertEqual(h.documento_identificacion, "2222333330101")  # normalizado

    def test_no_duplicar_documento(self):
        r = self.client.post(reverse("huespedes:nuevo"), {
            "nombres": "Otra", "apellidos": "Persona", "documento_identificacion": " 1234567890101 ",
        })
        self.assertContains(r, "Ya existe un huésped registrado con este documento")
        self.assertEqual(Huesped.objects.count(), 1)

    def test_buscar_por_nombre_o_documento(self):
        Huesped.objects.create(nombres="Pedro", apellidos="Xol", documento_identificacion="999")
        r = self.client.get(reverse("huespedes:lista"), {"q": "López"})
        self.assertEqual(list(r.context["object_list"]), [self.huesped])
        r = self.client.get(reverse("huespedes:lista"), {"q": "999"})
        self.assertEqual([h.nombres for h in r.context["object_list"]], ["Pedro"])

    def test_editar_huesped(self):
        self.client.post(reverse("huespedes:editar", args=[self.huesped.pk]), {
            "nombres": "Ana", "apellidos": "López", "documento_identificacion": "1234567890101", "telefono": "7777-0000",
        })
        self.huesped.refresh_from_db()
        self.assertEqual(self.huesped.telefono, "7777-0000")
