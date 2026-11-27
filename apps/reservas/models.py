"""RESERVA y ESTANCIA (HU-03 a HU-07)."""

import secrets
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class ReservaQuerySet(models.QuerySet):
    def vigentes(self):
        """Reservas que bloquean disponibilidad: Pendientes y Confirmadas."""
        return self.filter(estado__in=[Reserva.Estado.PENDIENTE, Reserva.Estado.CONFIRMADA])


def generar_codigo_reserva() -> str:
    alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin caracteres ambiguos (0/O, 1/I)
    return "R-" + timezone.localdate().strftime("%y%m") + "-" + "".join(secrets.choice(alfabeto) for _ in range(5))


class Reserva(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        CONFIRMADA = "CONFIRMADA", "Confirmada"
        CANCELADA = "CANCELADA", "Cancelada"
        COMPLETADA = "COMPLETADA", "Completada"

    ESTADOS_MODIFICABLES = (Estado.PENDIENTE, Estado.CONFIRMADA)

    codigo = models.CharField("código", max_length=16, unique=True, default=generar_codigo_reserva, editable=False)
    huesped = models.ForeignKey("huespedes.Huesped", on_delete=models.PROTECT, related_name="reservas")
    habitacion = models.ForeignKey("habitaciones.Habitacion", on_delete=models.PROTECT, related_name="reservas")
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reservas_registradas",
        help_text="Usuario que registró la reserva.",
    )
    fecha_entrada = models.DateField()
    fecha_salida = models.DateField()
    num_personas = models.PositiveSmallIntegerField("número de personas", validators=[MinValueValidator(1)])
    # Copia de la tarifa al momento de reservar: un cambio de tarifa posterior
    # no altera reservas ya confirmadas (HU-10).
    tarifa_noche = models.DecimalField(max_digits=10, decimal_places=2)
    total_estimado = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.CONFIRMADA)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    observaciones = models.TextField(blank=True)
    fecha_cancelacion = models.DateTimeField(null=True, blank=True)
    cancelada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )

    objects = ReservaQuerySet.as_manager()

    class Meta:
        db_table = "reserva"
        db_table_comment = "Reservas de habitación: huésped, fechas, personas y tarifa congelada (HU-04, HU-05)"
        ordering = ["-fecha_entrada", "-id"]
        indexes = [models.Index(fields=["habitacion", "fecha_entrada", "fecha_salida"], name="idx_reserva_rango")]
        constraints = [
            models.CheckConstraint(condition=Q(fecha_salida__gt=models.F("fecha_entrada")), name="ck_reserva_fechas"),
        ]

    def __str__(self) -> str:
        return self.codigo

    # --- Operaciones del diagrama de clases -------------------------------
    def calcular_noches(self) -> int:
        return (self.fecha_salida - self.fecha_entrada).days

    def calcular_total(self) -> Decimal:
        return (self.tarifa_noche * self.calcular_noches()).quantize(Decimal("0.01"))

    @property
    def es_modificable(self) -> bool:
        return self.estado in self.ESTADOS_MODIFICABLES and not hasattr(self, "estancia")

    @property
    def admite_checkin(self) -> bool:
        return self.estado == self.Estado.CONFIRMADA and not hasattr(self, "estancia")


class EstanciaQuerySet(models.QuerySet):
    def pendientes_de_facturar(self):
        from apps.facturacion.models import Factura

        return self.filter(estado=Estancia.Estado.FINALIZADA).exclude(
            facturas__estado__in=[Factura.Estado.EMITIDA, Factura.Estado.PAGADA]
        )


class Estancia(models.Model):
    """Ocupación real derivada de una reserva: registra check-in y check-out."""

    class Estado(models.TextChoices):
        EN_CURSO = "EN_CURSO", "En curso"
        FINALIZADA = "FINALIZADA", "Finalizada"

    reserva = models.OneToOneField(Reserva, on_delete=models.PROTECT, related_name="estancia")
    checkin_real = models.DateTimeField("check-in real")
    checkout_real = models.DateTimeField("check-out real", null=True, blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.EN_CURSO)
    usuario_checkin = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    usuario_checkout = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )

    objects = EstanciaQuerySet.as_manager()

    class Meta:
        db_table = "estancia"
        db_table_comment = "Ocupación real: fecha y hora de check-in y check-out (HU-06, HU-07)"
        ordering = ["-checkin_real"]

    def __str__(self) -> str:
        return f"Estancia {self.reserva.codigo}"

    def noches(self, hasta: date | None = None) -> int:
        """Noches efectivamente cobrables (mínimo 1)."""
        inicio = timezone.localtime(self.checkin_real).date()
        if hasta is None:
            hasta = timezone.localtime(self.checkout_real).date() if self.checkout_real else timezone.localdate()
        return max(1, (hasta - inicio).days)
