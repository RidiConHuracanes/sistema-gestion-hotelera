"""Renderiza pantallas del SGH con datos demo (SQLite aparte) y las guarda como HTML autocontenido."""
import os, re, sys
from pathlib import Path
from datetime import date, timedelta

PROY = Path(sys.argv[1]); SALIDA = Path(sys.argv[2])
sys.path.insert(0, str(PROY)); os.chdir(PROY)
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
import django; django.setup()
from django.test import Client
from apps.cuentas.models import Usuario
from apps.facturacion.models import Factura
from apps.reservas.models import Estancia, Reserva

static_uri = (PROY / "static").resolve().as_uri()
def guardar(nombre, html, extra=""):
    html = re.sub(r'href="/static/([^"?]+)(\?[^"]*)?"', lambda m: f'href="{static_uri}/{m.group(1)}"', html)
    html = html.replace("</body>", extra + "</body>")
    (SALIDA / f"{nombre}.html").write_text(html, encoding="utf-8")
    print("ok", nombre)

def cli(usuario=None):
    c = Client(HTTP_HOST="localhost")
    if usuario: c.force_login(Usuario.objects.get(username=usuario))
    return c

def get(c, url, **params):
    r = c.get(url, params)
    assert r.status_code == 200, (url, r.status_code)
    return r.content.decode()

hoy = date.today()
guardar("01_login", get(cli(), "/login/"))
adm, rec, caj = cli("admin"), cli("recepcion"), cli("caja")
guardar("02_panel_admin", get(adm, "/"))
guardar("03_tablero", get(rec, "/habitaciones/tablero/"))
guardar("04_disponibilidad", get(rec, "/reservas/disponibilidad/", fecha_entrada=(hoy+timedelta(days=3)).isoformat(),
        fecha_salida=(hoy+timedelta(days=5)).isoformat(), num_personas=2))
guardar("05_reservas", get(rec, "/reservas/"))
r = Reserva.objects.filter(estado="CONFIRMADA").order_by("fecha_entrada").first()
guardar("06_reserva_detalle", get(rec, f"/reservas/{r.pk}/"))
guardar("07_estancias", get(rec, "/reservas/estancias/"))
e = Estancia.objects.filter(estado="EN_CURSO").first()
guardar("08_checkout", get(rec, f"/reservas/estancias/{e.pk}/checkout/"))
guardar("09_pendientes", get(caj, "/facturas/pendientes/"))
p = Estancia.objects.pendientes_de_facturar().first()
html = get(caj, f"/facturas/emitir/{p.pk}/")
html = html.replace('<option value="TARJETA">', '<option value="TARJETA" selected>')
guardar("10_emitir_tarjeta", html)
f = Factura.objects.filter(pago_tarjeta__isnull=False).first()
guardar("11_factura_tarjeta", get(caj, f"/facturas/{f.pk}/"))
guardar("12_facturas", get(caj, "/facturas/"))
desde = hoy.replace(day=1).isoformat(); hasta = hoy.isoformat()
guardar("13_ocupacion", get(adm, "/reportes/ocupacion/", desde=(hoy-timedelta(days=14)).isoformat(), hasta=hasta))
guardar("14_ingresos", get(adm, "/reportes/ingresos/", desde=(hoy-timedelta(days=30)).isoformat(), hasta=hasta))
guardar("15_usuarios", get(adm, "/usuarios/"))
guardar("16_habitaciones", get(adm, "/habitaciones/"))
