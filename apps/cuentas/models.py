"""Modelos de seguridad: ROL y USUARIO (HU-01, HU-12)."""

from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Rol(models.Model):
    """Perfil de acceso. Cada usuario tiene exactamente un rol."""

    RECEPCIONISTA = "RECEPCIONISTA"
    CAJA = "CAJA"
    ADMINISTRADOR = "ADMINISTRADOR"
    NOMBRES = [
        (RECEPCIONISTA, "Recepcionista"),
        (CAJA, "Personal de caja"),
        (ADMINISTRADOR, "Administrador / Gerente"),
    ]

    nombre = models.CharField(max_length=30, choices=NOMBRES, unique=True)
    descripcion = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "rol"
        verbose_name = "rol"
        verbose_name_plural = "roles"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.get_nombre_display()


class UsuarioManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Un superusuario técnico se asocia al rol Administrador.
        extra_fields.setdefault("rol", Rol.objects.get(nombre=Rol.ADMINISTRADOR))
        extra_fields.setdefault("nombre_completo", username)
        return super().create_superuser(username, email, password, **extra_fields)


class Usuario(AbstractUser):
    """Personal del hotel que usa el sistema.

    - La contraseña se almacena como hash (PBKDF2-SHA256 de Django).
    - ``is_active`` representa el campo ``activo`` del modelo ER.
    - ``last_login`` representa ``ultimo_acceso``.
    """

    nombre_completo = models.CharField(max_length=150)
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT, related_name="usuarios")

    objects = UsuarioManager()

    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "usuario"
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        ordering = ["username"]

    def __str__(self) -> str:
        return self.nombre_completo or self.username

    # --- Operaciones del diagrama de clases -------------------------------
    @property
    def activo(self) -> bool:
        return self.is_active

    @property
    def nombre_rol(self) -> str | None:
        return self.rol.nombre if self.rol_id else None

    def tiene_permiso(self, accion: str) -> bool:
        """Indica si el rol del usuario autoriza ``accion`` (ver permisos.py)."""
        from .permisos import rol_autorizado

        if not self.is_active:
            return False
        if self.is_superuser:
            return True
        return rol_autorizado(self.nombre_rol, accion)
