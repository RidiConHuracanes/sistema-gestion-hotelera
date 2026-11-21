from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Rol, Usuario


@admin.register(Rol)
class RolAdmin(admin.ModelAdmin):
    list_display = ("nombre", "descripcion")


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "nombre_completo", "rol", "is_active", "last_login")
    list_filter = ("rol", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Hotel", {"fields": ("nombre_completo", "rol")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Hotel", {"fields": ("nombre_completo", "email", "rol")}),)
