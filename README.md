# Sistema de Gestión Hotelera (SGH)

Aplicación web para la operación diaria de un hotel: huéspedes, disponibilidad, reservas, check-in/check-out, facturación, inventario de habitaciones y reportes gerenciales, con control de acceso por roles.

> Proyecto del curso **Ingeniería en Software** — Universidad Panamericana de Guatemala, Ingeniería en Sistemas y Ciencias Aplicadas.
> Catedrático: Mateo Juan Gaspar.

| Integrante | Carné |
|---|---|
| René Alejandro Osorio Natareno | 000130276 |
| Juan David Olayo García | 000126902 |
| José Alejandro López Cobo | 000110691 |
| Josué David López Recinos | 000151657 |

---

## Características

| Módulo | Historias | Rol |
|---|---|---|
| Autenticación y permisos por rol | HU-01 | Todos |
| Registro y búsqueda de huéspedes | HU-02 | Recepcionista |
| Consulta de disponibilidad en tiempo real | HU-03 | Recepcionista, Administrador |
| Reservas (crear, modificar, confirmar, cancelar) | HU-04, HU-05 | Recepcionista |
| Check-in / check-out con resumen de cuenta | HU-06, HU-07 | Recepcionista |
| Facturación correlativa, impresión, anulación auditada | HU-08, HU-09 | Caja, Administrador |
| Habitaciones, tipos y tarifas; tablero de estados | HU-10 | Administrador |
| Reportes de ocupación e ingresos (imprimir / CSV) | HU-11 | Administrador |
| Usuarios y roles | HU-12 | Administrador |

**Stack:** Python 3.12+ · Django 5.2 LTS · MySQL 8 (SQLite para desarrollo) · Bootstrap 5.

## Inicio rápido (Windows / PowerShell)

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```
```powershell
copy .env.example .env
```
```powershell
.venv\Scripts\python manage.py migrate
```
```powershell
.venv\Scripts\python manage.py seed_demo
```
```powershell
.venv\Scripts\python manage.py runserver
```

Abrir <http://127.0.0.1:8000> e ingresar con un usuario demo (contraseña `Hotel2026!`, definida en `seed_demo`):

| Usuario | Rol |
|---|---|
| `recepcion` | Recepcionista |
| `caja` | Personal de caja |
| `admin` | Administrador / Gerente |

Para usar **MySQL** consulte el [Manual de instalación](docs/08_manual_instalacion.md).

## Pruebas

```powershell
.venv\Scripts\python manage.py test
```

78 pruebas automatizadas, organizadas por historia de usuario (`tests/test_huXX_*.py`). Ver [Plan y reporte de pruebas](docs/06_plan_pruebas.md).

## Estructura

```
hotel/
├── config/                 Configuración Django (settings por variables de entorno, urls)
├── apps/
│   ├── cuentas/            Rol, Usuario, matriz de permisos (RBAC), panel, seed_demo
│   ├── habitaciones/       TipoHabitacion, Habitacion, tablero de estados
│   ├── huespedes/          Huesped
│   ├── reservas/           Reserva, Estancia + services.py (reglas de negocio)
│   ├── facturacion/        Factura, DetalleFactura, Secuencia + services.py
│   ├── reportes/           Ocupación e ingresos (services.py)
│   └── comun.py            Utilidades compartidas
├── templates/              Interfaz (Bootstrap 5, imprimible)
├── tests/                  Pruebas por historia de usuario
├── database/               Script de creación de BD y usuario MySQL
├── docs/                   Documentación de ingeniería de software
└── docker-compose.yml      MySQL 8 para desarrollo
```

## Documentación

| # | Documento | Contenido |
|---|---|---|
| 01 | [Especificación de Requisitos (ERS)](docs/01_ERS.md) | Alcance, actores, requisitos funcionales y no funcionales, reglas de negocio |
| 02 | [Casos de uso](docs/02_casos_de_uso.md) | Especificación detallada CU-01 a CU-12 |
| 03 | [Arquitectura de software](docs/03_arquitectura.md) | Vistas, capas, decisiones (ADR), seguridad, diagramas de estado |
| 04 | [Diseño de datos](docs/04_diseno_datos.md) | Diagrama de clases, modelo ER, diccionario de datos |
| 05 | [Diagramas de secuencia](docs/05_secuencias.md) | Secuencias de las HU centrales según la implementación |
| 06 | [Plan y reporte de pruebas](docs/06_plan_pruebas.md) | Estrategia, casos, resultados |
| 07 | [Matriz de trazabilidad](docs/07_matriz_trazabilidad.md) | HU → CU → RF → código → pruebas |
| 08 | [Manual de instalación y despliegue](docs/08_manual_instalacion.md) | Desarrollo, MySQL, producción |
| 09 | [Manual de usuario](docs/09_manual_usuario.md) | Guía por rol |
| 10 | [Gestión del proyecto](docs/10_gestion_proyecto.md) | Metodología, backlog, estándares, riesgos |
