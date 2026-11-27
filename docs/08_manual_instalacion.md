# 08 · Manual de instalación y despliegue

## 1. Requisitos
| Componente | Versión |
|---|---|
| Python | 3.12 o superior |
| MySQL | 8.0 / 8.4 (producción) |
| Git | Cualquiera reciente |
| Docker Desktop | Opcional, para levantar MySQL en desarrollo |

## 2. Instalación para desarrollo (SQLite)

```powershell
git clone <url-del-repositorio> hotel
```
```powershell
cd hotel
```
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

`migrate` crea las tablas y carga los tres roles (migración `cuentas/0002_roles_iniciales`). `seed_demo` crea usuarios, 15 habitaciones, huéspedes y movimientos de ejemplo; puede omitirse en producción.

## 3. Usar MySQL

### Opción A · Docker
```powershell
docker compose up -d
```
En `.env`:
```
DB_ENGINE=mysql
DB_NAME=hotel_db
DB_USER=hotel_user
DB_PASSWORD=hotel_dev_2026
DB_HOST=127.0.0.1
DB_PORT=3306
```

### Opción B · MySQL instalado (con MySQL Workbench)
1. Copie `database/mysql_setup.sql`, cambie `cambie-esta-clave` por una contraseña segura y guárdelo como `database/mysql_setup_local.sql` (Git lo ignora).
2. En **MySQL Workbench** conéctese como `root`, abra el archivo con **File → Open SQL Script…** y ejecútelo con el rayo (⚡). También puede hacerse por consola:
   ```powershell
   Get-Content database\mysql_setup_local.sql | mysql -u root -p
   ```
3. Configure `.env` como en la opción A con su contraseña.
4. Cree las tablas:
   ```powershell
   .venv\Scripts\python manage.py migrate
   ```

Para ejecutar las pruebas sobre MySQL basta con `python manage.py test` con `DB_ENGINE=mysql` (Django crea y destruye `test_hotel_db`).

## 4. Primer administrador (producción)

```powershell
.venv\Scripts\python manage.py createsuperuser
```
El superusuario queda asociado automáticamente al rol Administrador. Desde **Usuarios** cree después las cuentas del personal; el panel técnico `/admin/` queda reservado para soporte.

## 5. Despliegue en producción

1. Variables de entorno obligatorias:
   - `DJANGO_DEBUG=False`
   - `DJANGO_SECRET_KEY` = cadena aleatoria de 50+ caracteres (generar con `python -c "import secrets; print(secrets.token_urlsafe(50))"`)
   - `DJANGO_ALLOWED_HOSTS=sgh.mihotel.com` y `DJANGO_CSRF_TRUSTED_ORIGINS=https://sgh.mihotel.com`
   - Credenciales de MySQL.
2. Archivos estáticos:
   ```powershell
   .venv\Scripts\python manage.py collectstatic --noinput
   ```
3. Servidor de aplicaciones: **Gunicorn** (Linux) o **Waitress** (Windows), detrás de **Nginx** o **IIS** con certificado TLS. Ejemplo en Windows:
   ```powershell
   .venv\Scripts\python -m pip install waitress
   ```
   ```powershell
   .venv\Scripts\waitress-serve --listen=127.0.0.1:8000 config.wsgi:application
   ```
4. Verificación previa:
   ```powershell
   .venv\Scripts\python manage.py check --deploy
   ```

## 6. Respaldo y recuperación (RNF-10)

Respaldo diario (Programador de tareas de Windows o cron):
```powershell
mysqldump -u hotel_user -p --single-transaction --routines hotel_db > respaldo_hotel_$(Get-Date -Format yyyyMMdd).sql
```
Restauración:
```powershell
Get-Content respaldo_hotel_20261121.sql | mysql -u hotel_user -p hotel_db
```
Conservar 30 días de respaldos, con una copia fuera del servidor.

## 7. Configuración del negocio

| Variable | Por defecto | Uso |
|---|---|---|
| `HOTEL_NOMBRE` | Hotel Panamericano | Encabezado y facturas |
| `HOTEL_MONEDA` | Q | Símbolo monetario |
| `HOTEL_TASA_IMPUESTO` | 0.12 | IVA aplicado al subtotal |
| `LOG_LEVEL` | INFO | Nivel de la bitácora `sgh.*` |

## 8. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Can't connect to MySQL server` | MySQL apagado o puerto distinto | Verificar servicio / `docker compose ps`, `DB_HOST`, `DB_PORT` |
| `Access denied for user 'hotel_user'` | Contraseña de `.env` distinta a la de MySQL | Alinear `DB_PASSWORD` |
| Estilos no cargan con `DEBUG=False` | Faltan estáticos | `collectstatic` y servir `staticfiles/` desde el proxy |
| `CSRF verification failed` tras HTTPS | Origen no confiable | Agregar el dominio en `DJANGO_CSRF_TRUSTED_ORIGINS` |
