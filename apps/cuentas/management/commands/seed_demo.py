"""Carga datos de demostración: usuarios por rol, inventario, huéspedes y movimientos.

Uso:  python manage.py seed_demo [--password CLAVE]
"""

from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.cuentas.models import Rol, Usuario
from apps.facturacion import services as caja
from apps.habitaciones.models import Habitacion, TipoHabitacion
from apps.huespedes.models import Huesped
from apps.reservas import services as recepcion
from apps.reservas.models import Estancia, Reserva

TIPOS = [
    ("Sencilla", 1, "350.00", "Cama individual, baño privado"),
    ("Doble", 2, "550.00", "Cama matrimonial o dos camas"),
    ("Familiar", 4, "850.00", "Dos camas matrimoniales"),
    ("Suite", 2, "1200.00", "Sala, jacuzzi y vista panorámica"),
]
HUESPEDES = [
    ("Ana Lucía", "Méndez Castillo", "2456789010101", "5512-3344", "ana.mendez@example.com", "Guatemalteca"),
    ("Carlos", "Pérez Ajú", "1987654320101", "4433-2211", "cperez@example.com", "Guatemalteca"),
    ("María José", "Hernández", "P-MX4455667", "+52 55 1234 5678", "mjh@example.com", "Mexicana"),
    ("John", "Smith", "P-US9988776", "+1 202 555 0147", "jsmith@example.com", "Estadounidense"),
    ("Lucía", "Ramírez Cifuentes", "3011223340101", "3322-1100", "", "Guatemalteca"),
]


class Command(BaseCommand):
    help = "Carga datos de demostración (idempotente para usuarios, tipos, habitaciones y huéspedes)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="Hotel2026!", help="Contraseña para los usuarios demo.")

    @transaction.atomic
    def handle(self, *args, password, **opts):
        roles = {r.nombre: r for r in Rol.objects.all()}
        usuarios = {}
        for username, nombre, rol in [
            ("admin", "Gerencia General", Rol.ADMINISTRADOR),
            ("recepcion", "Recepción Turno A", Rol.RECEPCIONISTA),
            ("caja", "Caja Principal", Rol.CAJA),
        ]:
            u, creado = Usuario.objects.get_or_create(
                username=username,
                defaults={"nombre_completo": nombre, "rol": roles[rol], "email": f"{username}@hotel.local"},
            )
            if creado:
                u.set_password(password)
                u.save()
            usuarios[username] = u

        tipos = {}
        for nombre, cap, tarifa, desc in TIPOS:
            tipos[nombre], _ = TipoHabitacion.objects.get_or_create(
                nombre=nombre, defaults={"capacidad": cap, "tarifa_noche": Decimal(tarifa), "descripcion": desc}
            )
        plan = {1: ["Sencilla", "Sencilla", "Doble", "Doble", "Familiar"],
                2: ["Doble", "Doble", "Familiar", "Suite", "Suite"],
                3: ["Sencilla", "Doble", "Doble", "Familiar", "Suite"]}
        for piso, lista in plan.items():
            for i, tipo in enumerate(lista, start=1):
                Habitacion.objects.get_or_create(numero=f"{piso}{i:02d}", defaults={"piso": piso, "tipo": tipos[tipo]})

        huespedes = []
        for n, a, doc, tel, mail, nac in HUESPEDES:
            h, _ = Huesped.objects.get_or_create(
                documento_identificacion=doc,
                defaults={"nombres": n, "apellidos": a, "telefono": tel, "email": mail, "nacionalidad": nac},
            )
            huespedes.append(h)

        if Reserva.objects.exists():
            self.stdout.write(self.style.WARNING("Ya existen reservas; se omiten los movimientos demo."))
        else:
            self._movimientos(usuarios, huespedes)

        self.stdout.write(self.style.SUCCESS(
            f"Datos demo listos. Usuarios: admin / recepcion / caja  ·  contraseña: {password}"
        ))

    def _movimientos(self, usuarios, huespedes):
        """Crea historia reciente: estancias pasadas facturadas, una en curso y reservas futuras."""
        rec, caj = usuarios["recepcion"], usuarios["caja"]
        hoy = timezone.localdate()
        ahora = timezone.now()
        hab = {h.numero: h for h in Habitacion.objects.all()}

        def estancia_pasada(huesped, numero, dias_atras, noches, metodo):
            entrada = hoy - timedelta(days=dias_atras)
            r = Reserva.objects.create(
                huesped=huesped, habitacion=hab[numero], usuario=rec, fecha_entrada=entrada,
                fecha_salida=entrada + timedelta(days=noches), num_personas=1,
                tarifa_noche=hab[numero].tipo.tarifa_noche,
                total_estimado=hab[numero].tipo.tarifa_noche * noches, estado=Reserva.Estado.COMPLETADA,
            )
            e = Estancia.objects.create(
                reserva=r, usuario_checkin=rec, usuario_checkout=rec, estado=Estancia.Estado.FINALIZADA,
                checkin_real=ahora - timedelta(days=dias_atras),
                checkout_real=ahora - timedelta(days=dias_atras - noches),
            )
            if metodo != "TARJETA":
                return caja.emitir_factura(e, usuario=caj, metodo_pago=metodo)
            # Voucher de demostración (datos inventados, solo últimos 4 dígitos).
            f = caja.emitir_factura(e, usuario=caj, metodo_pago=metodo, cobrar=False)
            n = f.pk
            return caja.registrar_pago(f, usuario=caj, datos_tarjeta={
                "procesador": "BAC Credomatic", "marca": "VISA" if (n // 2) % 2 else "MASTERCARD",
                "tipo": "CREDITO" if (n // 2) % 2 else "DEBITO", "ultimos_digitos": f"{4100 + n:04d}",
                "numero_autorizacion": f"{700000 + n * 137:06d}", "referencia": f"{90000000 + n * 4711}",
                "terminal_id": "10000001", "monto": f.total, "fecha_transaccion": e.checkout_real,
            })

        estancia_pasada(huespedes[0], "101", 12, 3, "EFECTIVO")
        estancia_pasada(huespedes[1], "203", 9, 2, "TARJETA")
        f = estancia_pasada(huespedes[2], "204", 6, 4, "TRANSFERENCIA")
        estancia_pasada(huespedes[3], "103", 4, 2, "TARJETA")
        caja.anular_factura(f, usuario=usuarios["admin"], motivo="Demo: NIT incorrecto")

        # Huésped alojado ahora (check-in hoy, sale en 2 días)
        r = recepcion.crear_reserva(
            usuario=rec, huesped=huespedes[4], habitacion=hab["202"], fecha_entrada=hoy,
            fecha_salida=hoy + timedelta(days=2), num_personas=2,
        )
        recepcion.registrar_checkin(r, usuario=rec)
        # Llegada de hoy pendiente de check-in y reservas futuras
        recepcion.crear_reserva(usuario=rec, huesped=huespedes[0], habitacion=hab["301"], fecha_entrada=hoy,
                                fecha_salida=hoy + timedelta(days=1), num_personas=1)
        recepcion.crear_reserva(usuario=rec, huesped=huespedes[1], habitacion=hab["305"],
                                fecha_entrada=hoy + timedelta(days=5), fecha_salida=hoy + timedelta(days=8),
                                num_personas=2)
        recepcion.crear_reserva(usuario=rec, huesped=huespedes[3], habitacion=hab["105"],
                                fecha_entrada=hoy + timedelta(days=10), fecha_salida=hoy + timedelta(days=12),
                                num_personas=3, confirmar=False)
        hab["204"].cambiar_estado(Habitacion.Estado.MANTENIMIENTO)
        hab["103"].cambiar_estado(Habitacion.Estado.LIMPIEZA)
