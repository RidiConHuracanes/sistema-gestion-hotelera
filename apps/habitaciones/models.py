"""Inventario del hotel: TIPO_HABITACION y HABITACION (HU-10)."""

from datetime import date

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class TipoHabitacion(models.Model):
    nombre = models.CharField(max_length=50, unique=True, help_text="Ej.: Sencilla, Doble, Suite")
    capacidad = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    tarifa_noche = models.DecimalField(
        "tarifa por noche", max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    descripcion = models.CharField(max_length=255, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "tipo_habitacion"
        db_table_comment = "Categorías de habitación con tarifa por noche y capacidad (HU-10)"
        verbose_name = "tipo de habitación"
        verbose_name_plural = "tipos de habitación"
        ordering = ["tarifa_noche", "nombre"]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.capacidad} pers.)"


class HabitacionQuerySet(models.QuerySet):
    def operativas(self):
        """Habitaciones que pueden ofrecerse: activas y fuera de mantenimiento."""
        return self.filter(activa=True, tipo__activo=True).exclude(estado=Habitacion.Estado.MANTENIMIENTO)

    def disponibles(self, entrada: date, salida: date, personas: int = 1, tipo=None, excluir_reserva=None):
        """Habitaciones sin reservas vigentes traslapadas en [entrada, salida) (HU-03).

        Dos rangos se traslapan si ``entrada < otra.salida`` y ``salida > otra.entrada``.
        La salida es exclusiva: un huésped puede entrar el día que otro sale.
        """
        from apps.reservas.models import Reserva

        ocupadas = Reserva.objects.vigentes().filter(fecha_entrada__lt=salida, fecha_salida__gt=entrada)
        if excluir_reserva is not None:
            ocupadas = ocupadas.exclude(pk=excluir_reserva.pk)
        qs = self.operativas().filter(tipo__capacidad__gte=personas).exclude(
            pk__in=ocupadas.values("habitacion_id")
        )
        if tipo is not None:
            qs = qs.filter(tipo=tipo)
        return qs.select_related("tipo")


class Habitacion(models.Model):
    class Estado(models.TextChoices):
        DISPONIBLE = "DISPONIBLE", "Disponible"
        OCUPADA = "OCUPADA", "Ocupada"
        LIMPIEZA = "LIMPIEZA", "Limpieza"
        MANTENIMIENTO = "MANTENIMIENTO", "Mantenimiento"

    tipo = models.ForeignKey(TipoHabitacion, on_delete=models.PROTECT, related_name="habitaciones")
    numero = models.CharField("número", max_length=10, unique=True)
    piso = models.SmallIntegerField()
    estado = models.CharField(max_length=15, choices=Estado.choices, default=Estado.DISPONIBLE)
    activa = models.BooleanField(default=True, help_text="Desmarque para dar de baja sin borrar el historial.")

    objects = HabitacionQuerySet.as_manager()

    class Meta:
        db_table = "habitacion"
        db_table_comment = "Habitaciones físicas del hotel con número, piso y estado operativo (HU-10)"
        verbose_name = "habitación"
        verbose_name_plural = "habitaciones"
        ordering = ["piso", "numero"]

    def __str__(self) -> str:
        return f"Hab. {self.numero}"

    # Transiciones operativas permitidas para el estado físico de la habitación.
    TRANSICIONES = {
        Estado.DISPONIBLE: {Estado.OCUPADA, Estado.MANTENIMIENTO, Estado.LIMPIEZA},
        Estado.OCUPADA: {Estado.LIMPIEZA},
        Estado.LIMPIEZA: {Estado.DISPONIBLE, Estado.MANTENIMIENTO},
        Estado.MANTENIMIENTO: {Estado.DISPONIBLE, Estado.LIMPIEZA},
    }

    def esta_disponible(self, entrada: date, salida: date, excluir_reserva=None) -> bool:
        return Habitacion.objects.disponibles(entrada, salida, excluir_reserva=excluir_reserva).filter(pk=self.pk).exists()

    def cambiar_estado(self, nuevo: str) -> None:
        if nuevo == self.estado:
            return
        if nuevo not in self.TRANSICIONES[self.Estado(self.estado)]:
            raise ValidationError(
                f"No se puede pasar la habitación {self.numero} de {self.get_estado_display()} "
                f"a {self.Estado(nuevo).label}."
            )
        self.estado = nuevo
        self.save(update_fields=["estado"])
