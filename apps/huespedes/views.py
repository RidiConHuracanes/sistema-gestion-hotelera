from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from apps.cuentas.permisos import PermisoRequeridoMixin

from .forms import HuespedForm
from .models import Huesped


class HuespedListView(PermisoRequeridoMixin, ListView):
    permiso = "huespedes.gestionar"
    model = Huesped
    template_name = "huespedes/lista.html"
    paginate_by = 20

    def get_queryset(self):
        qs = Huesped.objects.all()
        q = self.request.GET.get("q", "").strip()
        if q:
            filtro = Q(documento_identificacion__icontains=q.replace(" ", ""))
            for palabra in q.split():
                filtro |= Q(nombres__icontains=palabra) | Q(apellidos__icontains=palabra)
            qs = qs.filter(filtro)
        return qs


class HuespedFormMixin(PermisoRequeridoMixin):
    permiso = "huespedes.gestionar"
    model = Huesped
    form_class = HuespedForm
    template_name = "form.html"

    def get_success_url(self):
        siguiente = self.request.GET.get("next")
        if siguiente and siguiente.startswith("/"):
            return f"{siguiente}{'&' if '?' in siguiente else '?'}huesped={self.object.pk}"
        return reverse("huespedes:detalle", args=[self.object.pk])

    def form_valid(self, form):
        messages.success(self.request, "Huésped guardado correctamente.")
        return super().form_valid(form)


class HuespedCreateView(HuespedFormMixin, CreateView):
    extra_context = {"titulo": "Registrar huésped"}


class HuespedUpdateView(HuespedFormMixin, UpdateView):
    extra_context = {"titulo": "Editar huésped"}


class HuespedDetailView(PermisoRequeridoMixin, DetailView):
    permiso = "huespedes.gestionar"
    model = Huesped
    template_name = "huespedes/detalle.html"
