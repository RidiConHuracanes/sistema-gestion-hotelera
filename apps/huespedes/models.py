"""HUESPED: datos personales y de contacto del cliente (HU-02)."""

from django.db import models


class Huesped(models.Model):
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    documento_identificacion = models.CharField(
        "documento de identificación", max_length=30, unique=True, help_text="DPI, pasaporte u otro documento."
    )
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    email = models.EmailField("correo electrónico", blank=True)
    nacionalidad = models.CharField(max_length=60, blank=True)
    direccion = models.CharField("dirección", max_length=255, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "huesped"
        db_table_comment = "Clientes registrados con su documento de identificación y contacto (HU-02)"
        verbose_name = "huésped"
        verbose_name_plural = "huéspedes"
        ordering = ["apellidos", "nombres"]

    def __str__(self) -> str:
        return f"{self.nombre_completo} ({self.documento_identificacion})"

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"

    def save(self, *args, **kwargs):
        # Normaliza el documento para que la restricción de unicidad sea efectiva.
        self.documento_identificacion = self.documento_identificacion.strip().upper().replace(" ", "")
        super().save(*args, **kwargs)

    def historial_reservas(self):
        return self.reservas.select_related("habitacion__tipo").order_by("-fecha_entrada")
