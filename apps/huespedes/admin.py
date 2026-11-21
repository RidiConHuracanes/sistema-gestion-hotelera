from django.contrib import admin

from .models import Huesped


@admin.register(Huesped)
class HuespedAdmin(admin.ModelAdmin):
    list_display = ("apellidos", "nombres", "documento_identificacion", "telefono", "email")
    search_fields = ("nombres", "apellidos", "documento_identificacion")
