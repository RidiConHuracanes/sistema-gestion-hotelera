from django import forms

from .models import Huesped


class HuespedForm(forms.ModelForm):
    class Meta:
        model = Huesped
        fields = ["nombres", "apellidos", "documento_identificacion", "telefono", "email", "nacionalidad", "direccion"]

    def clean_documento_identificacion(self):
        doc = self.cleaned_data["documento_identificacion"].strip().upper().replace(" ", "")
        if Huesped.objects.filter(documento_identificacion=doc).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe un huésped registrado con este documento.")
        return doc
