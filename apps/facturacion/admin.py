from django.contrib import admin

from .models import DetalleFactura, Factura


class DetalleInline(admin.TabularInline):
    model = DetalleFactura
    extra = 0
    readonly_fields = ("concepto", "cantidad", "precio_unitario", "subtotal")
    can_delete = False


@admin.register(Factura)
class FacturaAdmin(admin.ModelAdmin):
    list_display = ("numero_factura", "nombre_cliente", "fecha_emision", "total", "metodo_pago", "estado")
    list_filter = ("estado", "metodo_pago")
    search_fields = ("numero_factura", "nombre_cliente", "nit_cliente")
    inlines = [DetalleInline]

    def has_delete_permission(self, request, obj=None):
        return False  # las facturas solo se anulan

    def has_change_permission(self, request, obj=None):
        return False
