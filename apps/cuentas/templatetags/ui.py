"""Filtros de presentación compartidos por las plantillas."""

from decimal import Decimal

from django import forms, template
from django.conf import settings

register = template.Library()


@register.filter
def bs(campo):
    """Renderiza un campo de formulario con las clases de Bootstrap adecuadas."""
    widget = campo.field.widget
    if isinstance(widget, (forms.CheckboxInput,)):
        clase = "form-check-input"
    elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
        clase = "form-select"
    else:
        clase = "form-control"
    if campo.errors:
        clase += " is-invalid"
    return campo.as_widget(attrs={"class": clase})


@register.filter
def es_check(campo):
    return isinstance(campo.field.widget, forms.CheckboxInput)


@register.filter
def moneda(valor):
    if valor in (None, ""):
        return ""
    # Formato usado en Guatemala: coma para miles y punto decimal (Q 1,250.00)
    return f"{settings.HOTEL_MONEDA} {Decimal(valor):,.2f}"


ESTADO_COLOR = {
    "DISPONIBLE": "success", "OCUPADA": "danger", "LIMPIEZA": "warning", "MANTENIMIENTO": "secondary",
    "PENDIENTE": "warning", "CONFIRMADA": "primary", "CANCELADA": "secondary", "COMPLETADA": "success",
    "EN_CURSO": "info", "FINALIZADA": "success",
    "EMITIDA": "warning", "PAGADA": "success", "ANULADA": "danger",
}


@register.filter
def color_estado(estado):
    return ESTADO_COLOR.get(str(estado), "light")
