from django import forms

from .models import Factura


class EmitirFacturaForm(forms.Form):
    nit_cliente = forms.CharField(label="NIT", max_length=20, initial="CF")
    nombre_cliente = forms.CharField(label="Nombre en factura", max_length=150)
    metodo_pago = forms.ChoiceField(label="Método de pago", choices=Factura.MetodoPago.choices)
    cobrar = forms.BooleanField(
        label="Pago recibido", required=False, initial=True,
        help_text="Desmarque si el cobro se registrará después (la factura queda Emitida).",
    )


class CargoAdicionalForm(forms.Form):
    concepto = forms.CharField(max_length=150, required=False)
    cantidad = forms.IntegerField(min_value=1, required=False, initial=1)
    precio_unitario = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2, required=False)

    def clean(self):
        d = super().clean()
        if d.get("concepto") and d.get("precio_unitario") is None:
            self.add_error("precio_unitario", "Indique el precio del cargo.")
        return d


CargosFormSet = forms.formset_factory(CargoAdicionalForm, extra=3, max_num=10)


class BusquedaFacturaForm(forms.Form):
    q = forms.CharField(label="Número o huésped", required=False)
    desde = forms.DateField(label="Desde", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(label="Hasta", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    estado = forms.ChoiceField(label="Estado", required=False, choices=[("", "Todos")] + Factura.Estado.choices)


class AnularFacturaForm(forms.Form):
    motivo = forms.CharField(label="Motivo de anulación", max_length=255, widget=forms.Textarea(attrs={"rows": 2}))
    confirmar = forms.BooleanField(label="Confirmo que deseo anular esta factura", required=True)
