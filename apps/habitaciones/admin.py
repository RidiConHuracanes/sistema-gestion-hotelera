from django.contrib import admin

from .models import Habitacion, TipoHabitacion


@admin.register(TipoHabitacion)
class TipoHabitacionAdmin(admin.ModelAdmin):
    list_display = ("nombre", "capacidad", "tarifa_noche", "activo")


@admin.register(Habitacion)
class HabitacionAdmin(admin.ModelAdmin):
    list_display = ("numero", "piso", "tipo", "estado", "activa")
    list_filter = ("estado", "tipo", "piso", "activa")
    search_fields = ("numero",)
