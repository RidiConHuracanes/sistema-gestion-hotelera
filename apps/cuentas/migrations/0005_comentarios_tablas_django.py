"""Comentarios en español para las tablas internas de Django (solo MySQL).

Estas tablas las crea el framework y conservan su nombre en inglés; el
comentario explica su función al verlas en MySQL Workbench.
"""

from django.db import migrations

COMENTARIOS = {
    "django_migrations": "Django: historial de migraciones aplicadas (control de versiones del esquema)",
    "django_session": "Django: sesiones abiertas de los usuarios que iniciaron sesión (HU-01)",
    "django_content_type": "Django: catálogo de modelos (tablas) registrados en el sistema",
    "django_admin_log": "Django: bitácora de cambios hechos desde el panel técnico /admin",
    "auth_permission": "Django: permisos técnicos por modelo (agregar, cambiar, borrar, ver)",
    "auth_group": "Django: grupos de permisos del panel /admin (el SGH usa la tabla rol)",
    "auth_group_permissions": "Django: tabla puente entre grupos y permisos",
    "usuario_grupo": "Django: tabla puente usuario-grupo (no usada por el RBAC del SGH)",
    "usuario_permiso": "Django: tabla puente usuario-permiso (no usada por el RBAC del SGH)",
}


def comentar(apps, schema_editor):
    if schema_editor.connection.vendor != "mysql":
        return
    with schema_editor.connection.cursor() as cursor:
        for tabla, texto in COMENTARIOS.items():
            cursor.execute(
                f"ALTER TABLE {schema_editor.quote_name(tabla)} COMMENT = %s", [texto]
            )


class Migration(migrations.Migration):
    # MySQL no puede revertir DDL dentro de una transacción.
    atomic = False

    dependencies = [
        ("cuentas", "0004_comentarios_tablas"),
        ("admin", "0003_logentry_add_action_flag_choices"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("sessions", "0001_initial"),
    ]

    operations = [migrations.RunPython(comentar, migrations.RunPython.noop)]
