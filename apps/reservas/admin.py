from django.contrib import admin

from .models import Estancia, Reserva


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "huesped", "habitacion", "fecha_entrada", "fecha_salida", "estado", "total_estimado")
    list_filter = ("estado",)
    search_fields = ("codigo", "huesped__nombres", "huesped__apellidos", "huesped__documento_identificacion")
    readonly_fields = ("codigo", "fecha_creacion")


@admin.register(Estancia)
class EstanciaAdmin(admin.ModelAdmin):
    list_display = ("reserva", "checkin_real", "checkout_real", "estado")
    list_filter = ("estado",)
