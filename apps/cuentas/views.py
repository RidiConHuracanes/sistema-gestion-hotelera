import logging

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, ListView, UpdateView

from apps.comun import filtrar_por_fecha

from .forms import LoginForm, RestablecerPasswordForm, UsuarioCrearForm, UsuarioEditarForm
from .models import Usuario
from .permisos import PermisoRequeridoMixin, permiso_requerido

log = logging.getLogger("sgh.cuentas")


class LoginView(auth_views.LoginView):
    template_name = "cuentas/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        log.info("Inicio de sesión: %s", form.get_user().username)
        return super().form_valid(form)


@login_required
def panel(request):
    """Panel inicial, distinto según el rol (HU-01)."""
    from apps.facturacion.models import Factura
    from apps.habitaciones.models import Habitacion
    from apps.reservas.models import Estancia, Reserva

    hoy = timezone.localdate()
    u = request.user
    ctx = {"hoy": hoy}

    if u.tiene_permiso("habitaciones.tablero"):
        conteo = {e: 0 for e, _ in Habitacion.Estado.choices}
        for h in Habitacion.objects.filter(activa=True).values_list("estado", flat=True):
            conteo[h] += 1
        ctx["estados_habitacion"] = [(Habitacion.Estado(e).label, e, n) for e, n in conteo.items()]
    if u.tiene_permiso("estancias.checkin"):
        ctx["llegadas_hoy"] = Reserva.objects.filter(
            fecha_entrada=hoy, estado=Reserva.Estado.CONFIRMADA, estancia__isnull=True
        ).select_related("huesped", "habitacion")
        ctx["salidas_hoy"] = Estancia.objects.filter(
            estado=Estancia.Estado.EN_CURSO, reserva__fecha_salida__lte=hoy
        ).select_related("reserva__huesped", "reserva__habitacion")
    if u.tiene_permiso("facturas.emitir"):
        ctx["por_facturar"] = Estancia.objects.pendientes_de_facturar().count()
    if u.tiene_permiso("facturas.ver"):
        ctx["facturas_hoy"] = filtrar_por_fecha(Factura.objects.all(), "fecha_emision", hoy, hoy).exclude(
            estado=Factura.Estado.ANULADA
        )
    return render(request, "cuentas/panel.html", ctx)


class UsuarioListView(PermisoRequeridoMixin, ListView):
    permiso = "usuarios.gestionar"
    model = Usuario
    template_name = "cuentas/usuario_lista.html"
    paginate_by = 20

    def get_queryset(self):
        qs = Usuario.objects.select_related("rol")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(username__icontains=q) | Q(nombre_completo__icontains=q))
        return qs


class UsuarioCreateView(PermisoRequeridoMixin, CreateView):
    permiso = "usuarios.gestionar"
    model = Usuario
    form_class = UsuarioCrearForm
    template_name = "form.html"
    success_url = reverse_lazy("cuentas:usuarios")
    extra_context = {"titulo": "Nuevo usuario"}

    def form_valid(self, form):
        messages.success(self.request, "Usuario creado correctamente.")
        return super().form_valid(form)


class UsuarioUpdateView(PermisoRequeridoMixin, UpdateView):
    permiso = "usuarios.gestionar"
    model = Usuario
    form_class = UsuarioEditarForm
    template_name = "form.html"
    success_url = reverse_lazy("cuentas:usuarios")
    extra_context = {"titulo": "Editar usuario"}

    def form_valid(self, form):
        if form.instance.pk == self.request.user.pk and not form.cleaned_data["is_active"]:
            form.add_error("is_active", "No puede desactivar su propio usuario.")
            return self.form_invalid(form)
        messages.success(self.request, "Usuario actualizado. Los permisos aplican de inmediato.")
        return super().form_valid(form)


@permiso_requerido("usuarios.gestionar")
def usuario_password(request, pk):
    usuario = get_object_or_404(Usuario, pk=pk)
    form = RestablecerPasswordForm(usuario, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Contraseña de {usuario.username} restablecida.")
        return redirect("cuentas:usuarios")
    return render(request, "form.html", {"form": form, "titulo": f"Restablecer contraseña · {usuario.username}"})
