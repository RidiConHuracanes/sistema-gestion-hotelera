"""Carga los tres roles definidos en el análisis (sección 1.1 Actores del sistema)."""

from django.db import migrations

ROLES = [
    ("RECEPCIONISTA", "Registra huéspedes y reservas, consulta disponibilidad y realiza check-in y check-out."),
    ("CAJA", "Emite y controla las facturas y registra el método de pago."),
    ("ADMINISTRADOR", "Gestiona habitaciones, tarifas y usuarios; consulta reportes de ocupación e ingresos."),
]


def crear_roles(apps, schema_editor):
    Rol = apps.get_model("cuentas", "Rol")
    for nombre, descripcion in ROLES:
        Rol.objects.update_or_create(nombre=nombre, defaults={"descripcion": descripcion})


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0001_initial")]
    operations = [migrations.RunPython(crear_roles, migrations.RunPython.noop)]
