"""HU-01 Iniciar sesión · HU-12 Gestionar usuarios y roles."""

from django.urls import reverse

from apps.cuentas.models import Rol, Usuario
from apps.cuentas.permisos import PERMISOS, rol_autorizado

from .base import CLAVE, BaseHotelTest


class HU01InicioSesionTests(BaseHotelTest):
    def test_credenciales_validas_crean_sesion_y_muestran_panel(self):
        r = self.client.post(reverse("cuentas:login"), {"username": "recep", "password": CLAVE}, follow=True)
        self.assertTrue(r.context["user"].is_authenticated)
        self.assertContains(r, "Llegadas de hoy")  # panel de recepción

    def test_credenciales_invalidas_mensaje_generico(self):
        r = self.client.post(reverse("cuentas:login"), {"username": "recep", "password": "mala"})
        self.assertContains(r, "Usuario o contraseña incorrectos")
        r2 = self.client.post(reverse("cuentas:login"), {"username": "noexiste", "password": CLAVE})
        # El mismo mensaje para usuario inexistente: no revela qué dato falló.
        self.assertEqual(r.context["form"].non_field_errors(), r2.context["form"].non_field_errors())

    def test_usuario_inactivo_no_puede_ingresar(self):
        Usuario.objects.filter(pk=self.recep.pk).update(is_active=False)
        r = self.client.post(reverse("cuentas:login"), {"username": "recep", "password": CLAVE})
        self.assertContains(r, "Usuario o contraseña incorrectos")
        self.assertFalse(r.context["user"].is_authenticated)

    def test_contrasena_almacenada_como_hash(self):
        self.recep.refresh_from_db()
        self.assertNotEqual(self.recep.password, CLAVE)
        self.assertTrue(self.recep.password.startswith("pbkdf2_sha256$"))

    def test_rol_no_accede_a_modulos_ajenos(self):
        self.client.force_login(self.caja)
        self.assertEqual(self.client.get(reverse("reservas:nueva")).status_code, 403)
        self.assertEqual(self.client.get(reverse("reportes:indice")).status_code, 403)
        self.client.force_login(self.recep)
        self.assertEqual(self.client.get(reverse("facturacion:pendientes")).status_code, 403)
        self.assertEqual(self.client.get(reverse("cuentas:usuarios")).status_code, 403)

    def test_anonimo_redirige_a_login(self):
        r = self.client.get(reverse("reservas:lista"))
        self.assertRedirects(r, reverse("cuentas:login") + "?next=" + reverse("reservas:lista"))

    def test_matriz_de_permisos_consistente(self):
        for accion, roles in PERMISOS.items():
            self.assertTrue(roles, accion)
            self.assertTrue(roles <= {Rol.RECEPCIONISTA, Rol.CAJA, Rol.ADMINISTRADOR})
        self.assertTrue(rol_autorizado(Rol.ADMINISTRADOR, "reportes.ver"))
        self.assertFalse(rol_autorizado(Rol.CAJA, "reportes.ver"))


class HU12UsuariosTests(BaseHotelTest):
    def setUp(self):
        self.client.force_login(self.admin)

    def test_crear_usuario_con_un_rol(self):
        rol = Rol.objects.get(nombre=Rol.CAJA)
        r = self.client.post(reverse("cuentas:usuario_nuevo"), {
            "username": "caja2", "nombre_completo": "Caja Dos", "email": "c2@h.gt", "rol": rol.pk,
            "is_active": "on", "password1": CLAVE, "password2": CLAVE,
        })
        self.assertRedirects(r, reverse("cuentas:usuarios"))
        self.assertEqual(Usuario.objects.get(username="caja2").rol, rol)

    def test_username_unico(self):
        rol = Rol.objects.get(nombre=Rol.CAJA)
        r = self.client.post(reverse("cuentas:usuario_nuevo"), {
            "username": "recep", "nombre_completo": "X", "email": "x@h.gt", "rol": rol.pk,
            "password1": CLAVE, "password2": CLAVE,
        })
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors.get("username"))

    def test_desactivar_sin_borrar(self):
        self.client.post(reverse("cuentas:usuario_editar", args=[self.recep.pk]), {
            "nombre_completo": "Recep", "email": "r@h.gt", "rol": self.recep.rol_id,
        })
        self.recep.refresh_from_db()
        self.assertFalse(self.recep.is_active)
        self.assertTrue(Usuario.objects.filter(pk=self.recep.pk).exists())

    def test_admin_no_puede_desactivarse_a_si_mismo(self):
        r = self.client.post(reverse("cuentas:usuario_editar", args=[self.admin.pk]), {
            "nombre_completo": "Admin", "email": "a@h.gt", "rol": self.admin.rol_id,
        })
        self.assertEqual(r.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_cambio_de_rol_aplica_de_inmediato(self):
        otro = self.client_class()
        otro.force_login(self.recep)
        self.assertEqual(otro.get(reverse("facturacion:pendientes")).status_code, 403)
        self.client.post(reverse("cuentas:usuario_editar", args=[self.recep.pk]), {
            "nombre_completo": "Recep", "email": "r@h.gt", "rol": Rol.objects.get(nombre=Rol.CAJA).pk, "is_active": "on",
        })
        # Misma sesión, sin volver a iniciar: ya tiene permisos de caja.
        self.assertEqual(otro.get(reverse("facturacion:pendientes")).status_code, 200)
        self.assertEqual(otro.get(reverse("reservas:nueva")).status_code, 403)

    def test_desactivar_cierra_sesiones_activas(self):
        otro = self.client_class()
        otro.force_login(self.recep)
        Usuario.objects.filter(pk=self.recep.pk).update(is_active=False)
        r = otro.get(reverse("reservas:lista"))
        self.assertEqual(r.status_code, 302)
