from django import forms

from .models import Habitacion, TipoHabitacion


class TipoHabitacionForm(forms.ModelForm):
    class Meta:
        model = TipoHabitacion
        fields = ["nombre", "capacidad", "tarifa_noche", "descripcion", "activo"]
        help_texts = {"tarifa_noche": "El cambio de tarifa no altera reservas ya confirmadas."}


class HabitacionForm(forms.ModelForm):
    class Meta:
        model = Habitacion
        fields = ["numero", "piso", "tipo", "estado", "activa"]

    def clean_estado(self):
        estado = self.cleaned_data["estado"]
        if self.instance.pk and estado != self.instance.estado:
            if estado not in Habitacion.TRANSICIONES[Habitacion.Estado(self.instance.estado)]:
                raise forms.ValidationError(
                    f"Transición no permitida: {self.instance.get_estado_display()} → {Habitacion.Estado(estado).label}."
                )
        return estado
