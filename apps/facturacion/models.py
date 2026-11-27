"""FACTURA y DETALLE_FACTURA (HU-08, HU-09)."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Secuencia(models.Model):
    """Contador transaccional para numeración correlativa sin huecos ni duplicados."""

    nombre = models.CharField(max_length=30, unique=True)
    ultimo = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "secuencia"
        db_table_comment = "Contadores para numerar facturas sin repetir ni saltar (HU-08)"

    @classmethod
    def siguiente(cls, nombre: str) -> int:
        """Debe llamarse dentro de una transacción: bloquea la fila hasta el commit."""
        cls.objects.get_or_create(nombre=nombre)
        sec = cls.objects.select_for_update().get(nombre=nombre)
        sec.ultimo += 1
        sec.save(update_fields=["ultimo"])
        return sec.ultimo


class Factura(models.Model):
    class Estado(models.TextChoices):
        EMITIDA = "EMITIDA", "Emitida"
        PAGADA = "PAGADA", "Pagada"
        ANULADA = "ANULADA", "Anulada"

    class MetodoPago(models.TextChoices):
        EFECTIVO = "EFECTIVO", "Efectivo"
        TARJETA = "TARJETA", "Tarjeta"
        TRANSFERENCIA = "TRANSFERENCIA", "Transferencia"

    numero_factura = models.CharField("número de factura", max_length=20, unique=True)
    estancia = models.ForeignKey("reservas.Estancia", on_delete=models.PROTECT, related_name="facturas")
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="facturas_emitidas"
    )
    fecha_emision = models.DateTimeField("fecha de emisión", auto_now_add=True)
    nit_cliente = models.CharField("NIT del cliente", max_length=20, default="CF")
    nombre_cliente = models.CharField("nombre en factura", max_length=150)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    impuesto = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    metodo_pago = models.CharField("método de pago", max_length=15, choices=MetodoPago.choices)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.EMITIDA)
    # Auditoría de anulación (HU-09): nunca se elimina la factura.
    anulada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    fecha_anulacion = models.DateTimeField(null=True, blank=True)
    motivo_anulacion = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "factura"
        db_table_comment = "Comprobantes de pago con NIT, subtotal, IVA del 12 por ciento, total y anulación (HU-08, HU-09)"
        ordering = ["-fecha_emision"]
        indexes = [models.Index(fields=["fecha_emision", "estado"], name="idx_factura_fecha_estado")]

    def __str__(self) -> str:
        return self.numero_factura

    def calcular_totales(self) -> None:
        self.subtotal = sum((d.subtotal for d in self.detalles.all()), Decimal("0.00"))
        self.impuesto = (self.subtotal * settings.HOTEL_TASA_IMPUESTO).quantize(Decimal("0.01"))
        self.total = self.subtotal + self.impuesto

    @property
    def vigente(self) -> bool:
        return self.estado != self.Estado.ANULADA

    def delete(self, *args, **kwargs):
        raise models.ProtectedError("Las facturas no se eliminan; deben anularse.", {self})


class DetalleFactura(models.Model):
    factura = models.ForeignKey(Factura, on_delete=models.CASCADE, related_name="detalles")
    concepto = models.CharField(max_length=150)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "detalle_factura"
        db_table_comment = "Líneas de cada factura: hospedaje y cargos adicionales (HU-08)"
        verbose_name = "detalle de factura"
        verbose_name_plural = "detalles de factura"

    def save(self, *args, **kwargs):
        self.subtotal = (self.precio_unitario * self.cantidad).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)
