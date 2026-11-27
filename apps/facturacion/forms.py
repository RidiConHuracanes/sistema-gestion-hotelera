from django import forms

from .models import Factura, PagoTarjeta


class EmitirFacturaForm(forms.Form):
    nit_cliente = forms.CharField(label="NIT", max_length=20, initial="CF")
    nombre_cliente = forms.CharField(label="Nombre en factura", max_length=150)
    metodo_pago = forms.ChoiceField(label="Método de pago", choices=Factura.MetodoPago.choices)
    cobrar = forms.BooleanField(
        label="Pago recibido", required=False, initial=True,
        help_text="Desmarque si el cobro se registrará después (la factura queda Emitida).",
    )


class PagoTarjetaForm(forms.ModelForm):
    """Datos del voucher del POS. Solo se valida cuando el método es Tarjeta."""

    # Se acepta más largo para poder explicar el error si alguien pega el número completo.
    ultimos_digitos = forms.CharField(
        label="Últimos 4 dígitos", max_length=30,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "maxlength": "4", "placeholder": "1234", "autocomplete": "off"}),
    )

    class Meta:
        model = PagoTarjeta
        fields = [
            "procesador", "marca", "tipo", "ultimos_digitos", "numero_autorizacion",
            "referencia", "terminal_id", "monto", "fecha_transaccion", "aid", "tc",
        ]
        widgets = {
            "numero_autorizacion": forms.TextInput(attrs={"placeholder": "123456", "autocomplete": "off"}),
            "referencia": forms.TextInput(attrs={"inputmode": "numeric", "placeholder": "12345678", "autocomplete": "off"}),
            "terminal_id": forms.TextInput(attrs={"placeholder": "10000001", "autocomplete": "off"}),
            "monto": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "fecha_transaccion": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "aid": forms.TextInput(attrs={"placeholder": "A0000000031010", "autocomplete": "off"}),
            "tc": forms.TextInput(attrs={"autocomplete": "off"}),
        }

    def clean_ultimos_digitos(self):
        valor = (self.cleaned_data.get("ultimos_digitos") or "").replace(" ", "").replace("*", "")
        if len(valor) > 4:
            raise forms.ValidationError(
                "Por seguridad no se guarda el número completo de la tarjeta: escriba solo los últimos 4 dígitos."
            )
        if not (len(valor) == 4 and valor.isdigit()):
            raise forms.ValidationError("Escriba los últimos 4 dígitos de la tarjeta (solo números).")
        return valor

    def clean_numero_autorizacion(self):
        return (self.cleaned_data.get("numero_autorizacion") or "").strip().upper()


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
