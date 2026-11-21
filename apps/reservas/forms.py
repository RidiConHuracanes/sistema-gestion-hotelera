from datetime import timedelta

from django import forms
from django.utils import timezone

from apps.habitaciones.models import Habitacion, TipoHabitacion
from apps.huespedes.models import Huesped

from .models import Reserva

FECHA = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class DisponibilidadForm(forms.Form):
    fecha_entrada = forms.DateField(label="Entrada", widget=FECHA)
    fecha_salida = forms.DateField(label="Salida", widget=FECHA)
    num_personas = forms.IntegerField(label="Personas", min_value=1, initial=1)
    tipo = forms.ModelChoiceField(
        label="Tipo", queryset=TipoHabitacion.objects.filter(activo=True), required=False, empty_label="Todos"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        hoy = timezone.localdate()
        self.fields["fecha_entrada"].initial = hoy
        self.fields["fecha_salida"].initial = hoy + timedelta(days=1)

    def clean(self):
        datos = super().clean()
        e, s = datos.get("fecha_entrada"), datos.get("fecha_salida")
        if e and s and s <= e:
            raise forms.ValidationError("La fecha de salida debe ser posterior a la de entrada.")
        return datos


class ReservaForm(forms.ModelForm):
    confirmar = forms.BooleanField(
        label="Confirmar reserva de inmediato", required=False, initial=True,
        help_text="Desmarque para dejarla Pendiente (bloquea la habitación igualmente).",
    )

    class Meta:
        model = Reserva
        fields = ["huesped", "habitacion", "fecha_entrada", "fecha_salida", "num_personas", "observaciones"]
        widgets = {
            "fecha_entrada": FECHA,
            "fecha_salida": FECHA,
            "observaciones": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["huesped"].queryset = Huesped.objects.all()
        self.fields["habitacion"].queryset = Habitacion.objects.operativas().select_related("tipo")
        self.fields["habitacion"].label_from_instance = (
            lambda h: f"{h.numero} · {h.tipo.nombre} · cap. {h.tipo.capacidad} · Q{h.tipo.tarifa_noche}/noche"
        )
        if self.instance.pk:
            del self.fields["confirmar"]
            self.fields["huesped"].disabled = True

    def clean(self):
        datos = super().clean()
        e, s = datos.get("fecha_entrada"), datos.get("fecha_salida")
        if e and s and s <= e:
            self.add_error("fecha_salida", "La fecha de salida debe ser posterior a la de entrada.")
        return datos


class MotivoForm(forms.Form):
    motivo = forms.CharField(label="Motivo", max_length=255, widget=forms.Textarea(attrs={"rows": 2}))
