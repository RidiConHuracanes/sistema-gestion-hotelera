import csv
from datetime import timedelta

from django import forms
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.cuentas.permisos import permiso_requerido

from .services import reporte_ingresos, reporte_ocupacion

MAX_DIAS = 366


class RangoForm(forms.Form):
    desde = forms.DateField(label="Desde", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    hasta = forms.DateField(label="Hasta", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))

    def clean(self):
        d = super().clean()
        if d.get("desde") and d.get("hasta"):
            if d["hasta"] < d["desde"]:
                raise forms.ValidationError("La fecha final debe ser igual o posterior a la inicial.")
            if (d["hasta"] - d["desde"]).days >= MAX_DIAS:
                raise forms.ValidationError("El rango máximo es de un año.")
        return d


def _form(request):
    hoy = timezone.localdate()
    datos = request.GET if "desde" in request.GET else {
        "desde": (hoy.replace(day=1)).isoformat(), "hasta": hoy.isoformat(),
    }
    return RangoForm(datos)


@permiso_requerido("reportes.ver")
def indice(request):
    return render(request, "reportes/indice.html", {"form": _form(request)})


@permiso_requerido("reportes.ver")
def ocupacion(request):
    form = _form(request)
    rep = reporte_ocupacion(form.cleaned_data["desde"], form.cleaned_data["hasta"]) if form.is_valid() else None
    if rep and request.GET.get("formato") == "csv":
        resp = _csv(f"ocupacion_{rep.desde}_{rep.hasta}.csv")
        w = csv.writer(resp)
        w.writerow(["Fecha", "Habitaciones ocupadas", "Habitaciones activas", "% ocupación"])
        for d, n, p in rep.por_dia:
            w.writerow([d.isoformat(), n, rep.habitaciones, p])
        w.writerow([])
        w.writerow(["Total noches ocupadas", rep.noches_ocupadas, "Noches disponibles", rep.noches_disponibles])
        w.writerow(["% ocupación del período", rep.porcentaje])
        return resp
    return render(request, "reportes/ocupacion.html", {"form": form, "rep": rep})


@permiso_requerido("reportes.ver")
def ingresos(request):
    form = _form(request)
    rep = reporte_ingresos(form.cleaned_data["desde"], form.cleaned_data["hasta"]) if form.is_valid() else None
    if rep and request.GET.get("formato") == "csv":
        resp = _csv(f"ingresos_{rep.desde}_{rep.hasta}.csv")
        w = csv.writer(resp)
        w.writerow(["Factura", "Fecha", "Cliente", "Método", "Subtotal", "Impuesto", "Total"])
        for f in rep.facturas:
            w.writerow([
                f.numero_factura, timezone.localtime(f.fecha_emision).strftime("%Y-%m-%d %H:%M"),
                f.nombre_cliente, f.get_metodo_pago_display(), f.subtotal, f.impuesto, f.total,
            ])
        w.writerow([])
        w.writerow(["", "", "", "TOTAL", rep.subtotal, rep.impuesto, rep.total])
        return resp
    return render(request, "reportes/ingresos.html", {"form": form, "rep": rep})


def _csv(nombre: str) -> HttpResponse:
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{nombre}"'
    resp.write("﻿")  # BOM para que Excel respete los acentos
    return resp
