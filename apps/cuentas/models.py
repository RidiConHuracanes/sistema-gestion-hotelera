"""Modelos de seguridad: ROL y USUARIO (HU-01, HU-12)."""

from django.contrib.auth.models import AbstractUser, Group, Permission, UserManager
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models
from django.utils import timezone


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
        db_table_comment = "Perfiles de acceso del personal: Recepcionista, Caja y Administrador (HU-12)"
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
    - Los atributos heredados de Django conservan su nombre en Python
      (``username``, ``is_active``…) porque el framework los usa, pero en la
      base de datos las columnas y tablas quedan en español (``db_column``).
    """

    # --- Campos heredados de Django, con columnas en español ---------------
    username = models.CharField(
        "nombre de usuario",
        max_length=150,
        unique=True,
        validators=[UnicodeUsernameValidator()],
        error_messages={"unique": "Ya existe un usuario con ese nombre."},
        db_column="nombre_usuario",
    )
    password = models.CharField("contraseña", max_length=128, db_column="contrasena")
    last_login = models.DateTimeField("último acceso", blank=True, null=True, db_column="ultimo_acceso")
    email = models.EmailField("correo electrónico", blank=True, db_column="correo")
    is_superuser = models.BooleanField("superusuario", default=False, db_column="es_superusuario")
    is_staff = models.BooleanField("acceso al admin", default=False, db_column="es_personal_admin")
    is_active = models.BooleanField("activo", default=True, db_column="activo")
    date_joined = models.DateTimeField("fecha de alta", default=timezone.now, db_column="fecha_alta")
    groups = models.ManyToManyField(
        Group, blank=True, related_name="user_set", related_query_name="user",
        verbose_name="grupos", db_table="usuario_grupo",
    )
    user_permissions = models.ManyToManyField(
        Permission, blank=True, related_name="user_set", related_query_name="user",
        verbose_name="permisos", db_table="usuario_permiso",
    )
    # No se usan: el nombre está en ``nombre_completo``.
    first_name = None
    last_name = None

    nombre_completo = models.CharField(max_length=150)
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT, related_name="usuarios")

    objects = UsuarioManager()

    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "usuario"
        db_table_comment = "Personal del hotel que usa el sistema; contraseña cifrada y un rol (HU-01, HU-12)"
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
