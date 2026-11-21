# 03 · Documento de arquitectura de software

Estructura inspirada en el modelo de vistas 4+1 (Kruchten) y C4 (Brown).

## 1. Objetivos y restricciones arquitectónicas

| Impulsor | Decisión que provoca |
|---|---|
| Restricción: Django + MySQL (análisis, secciones 4 y 5) | Monolito Django con ORM sobre MySQL 8. |
| Evitar reservas duplicadas con varios recepcionistas (HU-04) | Transacciones + bloqueo pesimista de la fila de la habitación. |
| Correlativo de facturas único y sin huecos (HU-08) | Tabla `secuencia` bloqueada dentro de la transacción de emisión. |
| Acceso estrictamente por rol (HU-01, HU-12) | Matriz RBAC central consultada en cada petición. |
| Equipo pequeño, plazo académico, operación en un solo hotel | Monolito modular (no microservicios); despliegue en un servidor. |
| Mantenibilidad y pruebas | Capa de servicios separada de las vistas; pruebas por historia. |

## 2. Vista de contexto (C4 nivel 1)

```mermaid
flowchart TB
    rec([Recepcionista]) -->|reservas, check-in/out| sgh
    caj([Personal de caja]) -->|facturas| sgh
    adm([Administrador]) -->|inventario, usuarios, reportes| sgh
    sgh[["Sistema de Gestión Hotelera (SGH)"]]
    sgh -->|imprime| imp[(Impresora local)]
    sgh -.->|v2: FEL| sat[SAT – Facturación electrónica]
```

## 3. Vista de contenedores (C4 nivel 2)

```mermaid
flowchart LR
    nav["Navegador web<br/>HTML + Bootstrap 5"] -- "HTTPS (form POST / GET)" --> web
    subgraph Servidor
        web["Servidor web / proxy<br/>(IIS o Nginx)"] --> app["Aplicación Django 5.2<br/>Gunicorn / Waitress"]
        app --> static[/"Archivos estáticos"/]
    end
    app -- "SQL (PyMySQL, TCP 3306)" --> db[("MySQL 8<br/>hotel_db · utf8mb4")]
    app -- logs --> log[/"Bitácora sgh.*"/]
```

## 4. Vista lógica: módulos y capas

El sistema es un **monolito modular**: cada subdominio es una aplicación Django con sus modelos, formularios, vistas, URLs y plantillas.

```mermaid
flowchart TB
    subgraph Presentación
        T[Plantillas HTML] --- V[Vistas Django + Formularios]
    end
    subgraph Aplicación
        S1[reservas.services]:::svc
        S2[facturacion.services]:::svc
        S3[reportes.services]:::svc
        P[cuentas.permisos<br/>RBAC]:::svc
    end
    subgraph Dominio
        M[Modelos ORM<br/>Rol, Usuario, TipoHabitacion, Habitacion,<br/>Huesped, Reserva, Estancia, Factura, DetalleFactura, Secuencia]
    end
    subgraph Persistencia
        DB[(MySQL)]
    end
    V --> P
    V --> S1 & S2 & S3
    S1 & S2 & S3 --> M
    V -- "consultas simples / CRUD de catálogos" --> M
    M --> DB
    classDef svc fill:#e8eef6,stroke:#1f3a5f
```

| Aplicación | Responsabilidad | Depende de |
|---|---|---|
| `cuentas` | Rol, Usuario, matriz RBAC, login, panel, usuarios, `seed_demo` | — |
| `habitaciones` | Tipos, tarifas, habitaciones, estados, tablero | cuentas |
| `huespedes` | Huéspedes e historial | cuentas |
| `reservas` | Disponibilidad, reservas, estancias (check-in/out) | habitaciones, huespedes |
| `facturacion` | Facturas, detalle, correlativo, anulación | reservas |
| `reportes` | Ocupación e ingresos | reservas, facturacion, habitaciones |

**Reglas de dependencia:** las dependencias apuntan en un solo sentido (sin ciclos de importación entre módulos de dominio). Las vistas **no** cambian estados de negocio directamente: invocan funciones de `services.py`, que validan reglas, abren la transacción y registran la bitácora.

### 4.1 Mapeo con el diagrama de clases del análisis

| Operación (diagrama de clases) | Implementación |
|---|---|
| `Huesped.historialReservas()` | `Huesped.historial_reservas()` |
| `Habitacion.estaDisponible(entrada, salida)` | `Habitacion.esta_disponible()` → `HabitacionQuerySet.disponibles()` |
| `Habitacion.cambiarEstado(estado)` | `Habitacion.cambiar_estado()` con tabla de transiciones (RN-07) |
| `Reserva.calcularNoches()`, `calcularTotal()` | Métodos homónimos en `Reserva` |
| `Reserva.confirmar()`, `cancelar()` | `reservas.services.confirmar_reserva()`, `cancelar_reserva()` |
| `Estancia.registrarCheckIn()`, `registrarCheckOut()` | `reservas.services.registrar_checkin()`, `registrar_checkout()` |
| `Factura.calcularTotales()`, `anular()` | `Factura.calcular_totales()`, `facturacion.services.anular_factura()` |
| `Usuario.autenticar()` | Backend de autenticación de Django (`ModelBackend`) |
| `Usuario.tienePermiso(accion)` | `Usuario.tiene_permiso(accion)` → `cuentas.permisos.PERMISOS` |

## 5. Vista de procesos: concurrencia y transacciones

- `ATOMIC_REQUESTS = True`: cada petición HTTP es una transacción; si algo falla, no queda nada a medias.
- **Doble reserva:** `crear_reserva` y `modificar_reserva` ejecutan `SELECT … FOR UPDATE` sobre la habitación antes de verificar traslapes. Un segundo recepcionista que intente reservar la misma habitación espera al primero y luego ve la reserva ya creada, por lo que recibe «ya no está disponible».
- **Correlativo:** `Secuencia.siguiente('factura')` bloquea la fila del contador; el número se consume solo si la transacción hace *commit* (sin duplicados).
- **Una factura vigente por estancia:** la emisión bloquea la fila de la estancia antes de comprobar facturas existentes. (MySQL no admite índices únicos parciales, por eso la regla se garantiza por bloqueo y no por restricción `UNIQUE`.)

## 6. Diagramas de estado

### 6.1 Reserva
```mermaid
stateDiagram-v2
    [*] --> Pendiente: crear (sin confirmar)
    [*] --> Confirmada: crear
    Pendiente --> Confirmada: confirmar
    Pendiente --> Cancelada: cancelar
    Confirmada --> Cancelada: cancelar (sin check-in)
    Confirmada --> Completada: check-out
    Cancelada --> [*]
    Completada --> [*]
```

### 6.2 Habitación (RN-07)
```mermaid
stateDiagram-v2
    Disponible --> Ocupada: check-in
    Ocupada --> Limpieza: check-out
    Limpieza --> Disponible: marcar lista
    Disponible --> Mantenimiento: admin
    Limpieza --> Mantenimiento: admin
    Mantenimiento --> Disponible: admin habilita
    Mantenimiento --> Limpieza
    Disponible --> Limpieza
```

### 6.3 Factura
```mermaid
stateDiagram-v2
    [*] --> Pagada: emitir con pago recibido
    [*] --> Emitida: emitir sin pago
    Emitida --> Pagada: registrar pago
    Emitida --> Anulada: anular (motivo + confirmación)
    Pagada --> Anulada: anular (motivo + confirmación)
    Anulada --> [*]
```

## 7. Vista física (despliegue)

```mermaid
flowchart LR
    subgraph LAN del hotel
        pc1[PC Recepción] & pc2[PC Caja] & pc3[PC Gerencia] -->|HTTPS 443| srv
        subgraph srv [Servidor de aplicaciones]
            proxy[Nginx / IIS] --> wsgi[Gunicorn / Waitress<br/>Django SGH]
        end
        wsgi -->|3306| mysql[(Servidor MySQL 8)]
        mysql -.->|mysqldump diario| bkp[(Respaldo externo)]
    end
```

En desarrollo, todo corre en una sola máquina con `runserver` y SQLite o MySQL en Docker (`docker-compose.yml`).

## 8. Seguridad (OWASP Top 10)

| Riesgo | Mitigación implementada |
|---|---|
| A01 Control de acceso roto | Matriz RBAC central (`cuentas/permisos.py`) aplicada con `PermisoRequeridoMixin` / `@permiso_requerido` en **cada** vista; acciones que modifican datos solo por POST; el menú se genera desde la misma matriz. |
| A02 Fallas criptográficas | Hash PBKDF2-SHA256 de Django; cookies `Secure` y HTTPS en producción. |
| A03 Inyección | ORM con consultas parametrizadas; plantillas con *autoescape*. |
| A04 Diseño inseguro | Reglas críticas en la capa de servicios con transacciones y bloqueos; registros contables no se eliminan. |
| A05 Configuración insegura | `DEBUG`, `SECRET_KEY` y credenciales por variables de entorno; `X_FRAME_OPTIONS=DENY`, `nosniff`. |
| A07 Fallas de autenticación | Mensaje de error genérico; política de contraseñas; expiración de sesión; usuarios inactivos pierden sesión al instante. |
| A09 Registro y monitoreo | Bitácora `sgh.*` de inicios de sesión, reservas, check-in/out y emisión/anulación de facturas; campos de auditoría en BD. |
| Redirección abierta | El parámetro `next` se valida con `url_has_allowed_host_and_scheme`. |

**Pendientes recomendados:** bloqueo temporal tras intentos fallidos de inicio de sesión (p. ej. `django-axes`) y autenticación de dos factores para el administrador.

## 9. Decisiones de arquitectura (ADR)

| ADR | Decisión | Alternativas | Justificación |
|---|---|---|---|
| ADR-01 | Monolito modular Django (MVT) | Microservicios; SPA + API REST | Un solo hotel, equipo pequeño; menor complejidad operativa; Django aporta auth, admin, ORM y CSRF. |
| ADR-02 | Usuario personalizado `AbstractUser` + FK a `Rol` | Grupos/permisos nativos de Django | El análisis exige «exactamente un rol» por usuario; una FK lo garantiza en la BD. |
| ADR-03 | Capa `services.py` para reglas de negocio | Lógica en vistas o en `save()` | Reglas testeables sin HTTP, reutilizadas por vistas y por `seed_demo`. |
| ADR-04 | Bloqueo pesimista (`select_for_update`) | Bloqueo optimista con versión | Conflictos raros pero costosos (doble venta); la contención es baja. |
| ADR-05 | Copiar `tarifa_noche` en la reserva | Calcular siempre con la tarifa del tipo | HU-10: el cambio de tarifa no debe alterar reservas confirmadas. |
| ADR-06 | Rangos de fechas semiabiertos `[entrada, salida)` | Rangos cerrados | Permite que un huésped entre el día en que otro sale (práctica hotelera). |
| ADR-07 | Filtrar fechas con rangos `datetime` con zona horaria | Lookups `__date` | En MySQL `__date` depende de tablas de zona horaria del servidor. |
| ADR-08 | SQLite en desarrollo, MySQL en producción | Solo MySQL | Arranque inmediato para el equipo; el ORM abstrae diferencias; pruebas también ejecutables en MySQL. |
| ADR-09 | Interfaz server-side con Bootstrap (sin framework JS) | React/Vue | Menor curva y superficie de errores; suficiente para formularios operativos. |
