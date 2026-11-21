from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "SGH · Administración técnica"
admin.site.site_title = "SGH"

urlpatterns = [
    path("", include("apps.cuentas.urls")),
    path("habitaciones/", include("apps.habitaciones.urls")),
    path("huespedes/", include("apps.huespedes.urls")),
    path("reservas/", include("apps.reservas.urls")),
    path("facturas/", include("apps.facturacion.urls")),
    path("reportes/", include("apps.reportes.urls")),
    path("admin/", admin.site.urls),
]

handler403 = "django.views.defaults.permission_denied"
