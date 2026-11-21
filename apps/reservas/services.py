"""Capa de servicios (reglas de negocio) de reservas y estancias.

Las vistas nunca modifican modelos directamente: invocan estas funciones,
que validan las reglas de las historias de usuario y operan dentro de una
transacción. La fila de la habitación se bloquea con SELECT ... FOR UPDATE
para que dos recepcionistas no puedan reservar la misma habitación en
fechas traslapadas al mismo tiempo (HU-04).
"""

import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.habitaciones.models import Habitacion

from .models import Estancia, Reserva

log = logging.getLogger("sgh.reservas")
DOS_DECIMALES = Decimal("0.01")


def _validar_rango(entrada: date, salida: date, *, permitir_pasado: bool = False) -> None:
    if salida <= entrada:
        raise ValidationError("La fecha de salida debe ser posterior a la de entrada.")
    if not permitir_pasado and entrada < timezone.localdate():
        raise ValidationError("La fecha de entrada no puede estar en el pasado.")


def _bloquear_y_validar(habitacion: Habitacion, entrada: date, salida: date, personas: int, excluir=None) -> Habitacion:
    hab = Habitacion.objects.select_for_update().select_related("tipo").get(pk=habitacion.pk)
    if personas > hab.tipo.capacidad:
        raise ValidationError(
            f"La habitación {hab.numero} admite máximo {hab.tipo.capacidad} persona(s)."
        )
    if not hab.esta_disponible(entrada, salida, excluir_reserva=excluir):
        raise ValidationError(
            f"La habitación {hab.numero} ya no está disponible para las fechas indicadas."
        )
    return hab


@transaction.atomic
def crear_reserva(*, usuario, huesped, habitacion, fecha_entrada, fecha_salida, num_personas,
                  observaciones: str = "", confirmar: bool = True) -> Reserva:
    """CU-04. Guarda la reserva solo si la habitación sigue disponible al confirmar."""
    _validar_rango(fecha_entrada, fecha_salida)
    hab = _bloquear_y_validar(habitacion, fecha_entrada, fecha_salida, num_personas)
    reserva = Reserva(
        huesped=huesped,
        habitacion=hab,
        usuario=usuario,
        fecha_entrada=fecha_entrada,
        fecha_salida=fecha_salida,
        num_personas=num_personas,
        tarifa_noche=hab.tipo.tarifa_noche,
        observaciones=observaciones,
        estado=Reserva.Estado.CONFIRMADA if confirmar else Reserva.Estado.PENDIENTE,
    )
    reserva.total_estimado = reserva.calcular_total()
    reserva.save()
    log.info("Reserva %s creada por %s", reserva.codigo, usuario.username)
    return reserva


@transaction.atomic
def modificar_reserva(reserva: Reserva, *, usuario, habitacion, fecha_entrada, fecha_salida, num_personas,
                      observaciones: str = "") -> Reserva:
    """CU-05. Solo reservas Pendientes o Confirmadas sin check-in; revalida disponibilidad."""
    reserva = Reserva.objects.select_for_update().get(pk=reserva.pk)
    if not reserva.es_modificable:
        raise ValidationError("Solo se pueden modificar reservas Pendientes o Confirmadas sin check-in.")
    _validar_rango(fecha_entrada, fecha_salida, permitir_pasado=fecha_entrada == reserva.fecha_entrada)
    hab = _bloquear_y_validar(habitacion, fecha_entrada, fecha_salida, num_personas, excluir=reserva)
    # Si cambia el tipo de habitación se toma la tarifa vigente del nuevo tipo;
    # si no, se respeta la tarifa pactada originalmente.
    if hab.tipo_id != reserva.habitacion.tipo_id:
        reserva.tarifa_noche = hab.tipo.tarifa_noche
    reserva.habitacion = hab
    reserva.fecha_entrada = fecha_entrada
    reserva.fecha_salida = fecha_salida
    reserva.num_personas = num_personas
    reserva.observaciones = observaciones
    reserva.total_estimado = reserva.calcular_total()
    reserva.save()
    log.info("Reserva %s modificada por %s", reserva.codigo, usuario.username)
    return reserva


@transaction.atomic
def confirmar_reserva(reserva: Reserva, *, usuario) -> Reserva:
    reserva = Reserva.objects.select_for_update().get(pk=reserva.pk)
    if reserva.estado != Reserva.Estado.PENDIENTE:
        raise ValidationError("Solo se pueden confirmar reservas Pendientes.")
    reserva.estado = Reserva.Estado.CONFIRMADA
    reserva.save(update_fields=["estado"])
    return reserva


@transaction.atomic
def cancelar_reserva(reserva: Reserva, *, usuario, motivo: str = "") -> Reserva:
    """CU-05. La reserva se conserva con estado Cancelada y libera la habitación."""
    reserva = Reserva.objects.select_for_update().get(pk=reserva.pk)
    if not reserva.es_modificable:
        raise ValidationError("Solo se pueden cancelar reservas Pendientes o Confirmadas sin check-in.")
    reserva.estado = Reserva.Estado.CANCELADA
    reserva.fecha_cancelacion = timezone.now()
    reserva.cancelada_por = usuario
    if motivo:
        reserva.observaciones = (reserva.observaciones + f"\n[Cancelación] {motivo}").strip()
    reserva.save()
    log.info("Reserva %s cancelada por %s", reserva.codigo, usuario.username)
    return reserva


@transaction.atomic
def registrar_checkin(reserva: Reserva, *, usuario) -> Estancia:
    """CU-06. Abre la estancia y marca la habitación como Ocupada."""
    reserva = Reserva.objects.select_for_update().select_related("habitacion").get(pk=reserva.pk)
    if reserva.estado != Reserva.Estado.CONFIRMADA:
        raise ValidationError("Solo se permite check-in de reservas Confirmadas.")
    if Estancia.objects.filter(reserva=reserva).exists():
        raise ValidationError("Esta reserva ya tiene check-in registrado.")
    hoy = timezone.localdate()
    if hoy < reserva.fecha_entrada:
        raise ValidationError(f"El check-in está programado para el {reserva.fecha_entrada:%d/%m/%Y}.")
    if hoy >= reserva.fecha_salida:
        raise ValidationError("La fecha de salida de la reserva ya pasó; modifique la reserva antes del check-in.")
    hab = Habitacion.objects.select_for_update().get(pk=reserva.habitacion_id)
    if hab.estado != Habitacion.Estado.DISPONIBLE:
        raise ValidationError(
            f"La habitación {hab.numero} no está lista: se encuentra en estado {hab.get_estado_display()}."
        )
    estancia = Estancia.objects.create(reserva=reserva, checkin_real=timezone.now(), usuario_checkin=usuario)
    hab.cambiar_estado(Habitacion.Estado.OCUPADA)
    log.info("Check-in de %s por %s", reserva.codigo, usuario.username)
    return estancia


@dataclass(frozen=True)
class ResumenCuenta:
    noches: int
    tarifa_noche: Decimal
    subtotal: Decimal
    impuesto: Decimal
    total: Decimal


def calcular_resumen(estancia: Estancia) -> ResumenCuenta:
    noches = estancia.noches()
    tarifa = estancia.reserva.tarifa_noche
    subtotal = (tarifa * noches).quantize(DOS_DECIMALES)
    impuesto = (subtotal * settings.HOTEL_TASA_IMPUESTO).quantize(DOS_DECIMALES)
    return ResumenCuenta(noches, tarifa, subtotal, impuesto, subtotal + impuesto)


@transaction.atomic
def registrar_checkout(estancia: Estancia, *, usuario) -> ResumenCuenta:
    """CU-07. Finaliza la estancia, pasa la habitación a Limpieza y devuelve el resumen de cargos."""
    estancia = Estancia.objects.select_for_update().select_related("reserva__habitacion").get(pk=estancia.pk)
    if estancia.estado == Estancia.Estado.FINALIZADA:
        raise ValidationError("La estancia ya fue finalizada.")
    estancia.checkout_real = timezone.now()
    estancia.estado = Estancia.Estado.FINALIZADA
    estancia.usuario_checkout = usuario
    estancia.save()
    reserva = estancia.reserva
    reserva.estado = Reserva.Estado.COMPLETADA
    reserva.save(update_fields=["estado"])
    hab = Habitacion.objects.select_for_update().get(pk=reserva.habitacion_id)
    hab.cambiar_estado(Habitacion.Estado.LIMPIEZA)
    log.info("Check-out de %s por %s", reserva.codigo, usuario.username)
    return calcular_resumen(estancia)
