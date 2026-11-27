# 12 · Anexos

## Anexo A · Estructura del repositorio

```text
sistema-gestion-hotelera/
├── config/                 Configuración de Django (settings, urls, wsgi/asgi)
├── apps/
│   ├── cuentas/            Usuarios, roles, matriz de permisos (RBAC), datos demo
│   ├── huespedes/          Registro y búsqueda de huéspedes
│   ├── habitaciones/       Tipos, tarifas, habitaciones y tablero de estados
│   ├── reservas/           Disponibilidad, reservas, check-in y check-out
│   ├── facturacion/        Facturas, detalle, pago con tarjeta y numeración
│   └── reportes/           Reportes de ocupación e ingresos (pantalla y CSV)
├── templates/              Pantallas HTML (Bootstrap 5)
├── static/css/sgh.css      Estilos y paleta del hotel
├── tests/                  78 pruebas automatizadas, una suite por historia de usuario
├── database/               Script de creación de la base y el usuario en MySQL
├── docs/                   Esta documentación (Markdown) e imágenes
├── entrega/                Documento consolidado en Word y PDF
├── docker-compose.yml      MySQL de desarrollo en contenedor
├── requirements.txt        Dependencias de Python
└── .env.example            Plantilla de configuración (el .env real no se versiona)
```

Cada aplicación sigue la misma organización: `models.py` (datos), `services.py` (reglas de negocio con transacciones), `forms.py` (validación de entrada), `views.py` (orquestación y permisos), `urls.py` y `admin.py`.

## Anexo B · Tablas de la base de datos `hotel_db`

| Tabla | Contenido | HU |
|---|---|---|
| `rol` | Perfiles de acceso: Recepcionista, Caja y Administrador | HU-12 |
| `usuario` | Personal que usa el sistema, con contraseña cifrada y un rol | HU-01, HU-12 |
| `tipo_habitacion` | Categorías con tarifa por noche y capacidad | HU-10 |
| `habitacion` | Habitaciones físicas con número, piso y estado | HU-10 |
| `huesped` | Clientes con documento de identificación y contacto | HU-02 |
| `reserva` | Reservas con fechas, personas y tarifa congelada | HU-04, HU-05 |
| `estancia` | Check-in y check-out reales | HU-06, HU-07 |
| `factura` | Comprobantes con NIT, subtotal, IVA, total y anulación | HU-08, HU-09 |
| `detalle_factura` | Líneas de hospedaje y cargos adicionales | HU-08 |
| `pago_tarjeta` | Datos del voucher del POS (solo últimos 4 dígitos) | HU-08 |
| `secuencia` | Contador del correlativo de facturas | HU-08 |

Las tablas `auth_*` y `django_*` pertenecen al framework (sesiones, migraciones, permisos técnicos) y conservan su nombre original; su función se describe en el capítulo 04, sección 7.

## Anexo C · Usuarios de demostración

El comando `python manage.py seed_demo` carga habitaciones, huéspedes, reservas, estancias y facturas ficticias para presentaciones y pruebas de aceptación.

| Usuario | Rol |
|---|---|
| `admin` | Administrador / Gerente |
| `recepcion` | Recepcionista |
| `caja` | Personal de caja |

La contraseña inicial de los tres usuarios se indica en el `README.md` del repositorio y debe cambiarse antes de cualquier uso real.

## Anexo D · Comandos frecuentes

| Acción | Comando |
|---|---|
| Iniciar el servidor | `.venv\Scripts\python manage.py runserver` |
| Crear o actualizar las tablas | `.venv\Scripts\python manage.py migrate` |
| Cargar datos de demostración | `.venv\Scripts\python manage.py seed_demo` |
| Ejecutar las pruebas | `.venv\Scripts\python manage.py test tests` |
| Crear un administrador | `.venv\Scripts\python manage.py createsuperuser` |
