# 04 · Diseño de datos

## 1. Diagrama de clases (implementado)

```mermaid
classDiagram
    direction LR
    class Rol {
      +int id
      +string nombre «RECEPCIONISTA|CAJA|ADMINISTRADOR»
      +string descripcion
    }
    class Usuario {
      +int id
      +string nombre_usuario «único»
      +string nombre_completo
      +string contrasena «hash»
      +string correo
      +bool activo
      +datetime ultimo_acceso
      +tiene_permiso(accion) bool
    }
    class TipoHabitacion {
      +int id
      +string nombre «único»
      +int capacidad
      +decimal tarifa_noche
      +bool activo
    }
    class Habitacion {
      +int id
      +string numero «único»
      +int piso
      +EstadoHabitacion estado
      +bool activa
      +esta_disponible(entrada, salida) bool
      +cambiar_estado(nuevo)
    }
    class Huesped {
      +int id
      +string nombres
      +string apellidos
      +string documento_identificacion «único»
      +string telefono
      +string email
      +historial_reservas()
    }
    class Reserva {
      +int id
      +string codigo «único»
      +date fecha_entrada
      +date fecha_salida
      +int num_personas
      +decimal tarifa_noche
      +decimal total_estimado
      +EstadoReserva estado
      +calcular_noches() int
      +calcular_total() decimal
    }
    class Estancia {
      +int id
      +datetime checkin_real
      +datetime checkout_real
      +EstadoEstancia estado
      +noches() int
    }
    class Factura {
      +int id
      +string numero_factura «único»
      +datetime fecha_emision
      +decimal subtotal
      +decimal impuesto
      +decimal total
      +MetodoPago metodo_pago
      +EstadoFactura estado
      +calcular_totales()
    }
    class PagoTarjeta {
      +int id
      +string procesador
      +Marca marca
      +Tipo tipo
      +string ultimos_digitos «4 dígitos»
      +string numero_autorizacion
      +string referencia
      +string terminal_id
      +decimal monto
      +datetime fecha_transaccion
      +tarjeta_enmascarada() string
    }
    class DetalleFactura {
      +int id
      +string concepto
      +int cantidad
      +decimal precio_unitario
      +decimal subtotal
    }
    Rol "1" --> "0..*" Usuario : asigna
    TipoHabitacion "1" --> "0..*" Habitacion : clasifica
    Huesped "1" --> "0..*" Reserva : realiza
    Habitacion "1" --> "0..*" Reserva : se asigna a
    Usuario "1" --> "0..*" Reserva : registra
    Reserva "1" --> "0..1" Estancia : genera
    Estancia "1" --> "0..*" Factura : se factura en
    Usuario "1" --> "0..*" Factura : emite
    Factura "1" *-- "1..*" DetalleFactura : contiene
    Factura "1" *-- "0..1" PagoTarjeta : se paga con
```

> Cambio respecto al análisis: `Estancia → Factura` pasa de 0..1 a 0..\* porque una factura anulada se conserva y puede emitirse una nueva para la misma estancia. La regla «máximo una factura **vigente**» (RF-34) se garantiza en la capa de servicios.

## 2. Modelo entidad-relación (MySQL)

```mermaid
erDiagram
    ROL ||--o{ USUARIO : asigna
    TIPO_HABITACION ||--o{ HABITACION : clasifica
    HUESPED ||--o{ RESERVA : realiza
    HABITACION ||--o{ RESERVA : "se asigna a"
    USUARIO ||--o{ RESERVA : registra
    RESERVA ||--o| ESTANCIA : genera
    ESTANCIA ||--o{ FACTURA : "se factura en"
    USUARIO ||--o{ FACTURA : emite
    FACTURA ||--|{ DETALLE_FACTURA : contiene
    FACTURA ||--o| PAGO_TARJETA : "se paga con"

    ROL {
        bigint id PK
        varchar nombre UK
        varchar descripcion
    }
    USUARIO {
        bigint id PK
        bigint rol_id FK
        varchar nombre_usuario UK
        varchar nombre_completo
        varchar contrasena
        varchar correo
        bool activo
        datetime ultimo_acceso
    }
    TIPO_HABITACION {
        bigint id PK
        varchar nombre UK
        smallint capacidad
        decimal tarifa_noche
        varchar descripcion
        bool activo
    }
    HABITACION {
        bigint id PK
        bigint tipo_id FK
        varchar numero UK
        smallint piso
        varchar estado
        bool activa
    }
    HUESPED {
        bigint id PK
        varchar nombres
        varchar apellidos
        varchar documento_identificacion UK
        varchar telefono
        varchar email
        varchar nacionalidad
        varchar direccion
        datetime fecha_registro
    }
    RESERVA {
        bigint id PK
        varchar codigo UK
        bigint huesped_id FK
        bigint habitacion_id FK
        bigint usuario_id FK
        date fecha_entrada
        date fecha_salida
        smallint num_personas
        decimal tarifa_noche
        decimal total_estimado
        varchar estado
        datetime fecha_creacion
        text observaciones
        datetime fecha_cancelacion
        bigint cancelada_por_id FK
    }
    ESTANCIA {
        bigint id PK
        bigint reserva_id FK "UK"
        datetime checkin_real
        datetime checkout_real
        varchar estado
        bigint usuario_checkin_id FK
        bigint usuario_checkout_id FK
    }
    FACTURA {
        bigint id PK
        varchar numero_factura UK
        bigint estancia_id FK
        bigint usuario_id FK
        datetime fecha_emision
        varchar nit_cliente
        varchar nombre_cliente
        decimal subtotal
        decimal impuesto
        decimal total
        varchar metodo_pago
        varchar estado
        bigint anulada_por_id FK
        datetime fecha_anulacion
        varchar motivo_anulacion
    }
    PAGO_TARJETA {
        bigint id PK
        bigint factura_id FK "UK"
        varchar procesador
        varchar marca
        varchar tipo
        char ultimos_digitos
        varchar numero_autorizacion
        varchar referencia
        varchar terminal_id
        decimal monto
        datetime fecha_transaccion
        varchar aid
        varchar tc
        bigint registrado_por_id FK
        datetime fecha_registro
    }
    DETALLE_FACTURA {
        bigint id PK
        bigint factura_id FK
        varchar concepto
        int cantidad
        decimal precio_unitario
        decimal subtotal
    }
```

Tabla técnica adicional: **SECUENCIA** (`id`, `nombre` UK, `ultimo`) — contador transaccional del correlativo de facturas.

## 3. Diccionario de datos

Convenciones: `PK` llave primaria, `FK` llave foránea, `UK` único, `NN` no nulo. Montos en `DECIMAL(10|12,2)`; textos en `utf8mb4`.

### ROL
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | Identificador |
| nombre | VARCHAR(30) | UK, NN, dominio {RECEPCIONISTA, CAJA, ADMINISTRADOR} | Perfil de acceso |
| descripcion | VARCHAR(255) | | Responsabilidad del rol |

### USUARIO
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| rol_id | BIGINT | FK→ROL, NN, ON DELETE PROTECT | Exactamente un rol |
| nombre_usuario | VARCHAR(150) | UK, NN | Nombre de usuario para iniciar sesión |
| nombre_completo | VARCHAR(150) | NN | |
| contrasena | VARCHAR(128) | NN | Hash `pbkdf2_sha256$iter$sal$hash` |
| correo | VARCHAR(254) | | Correo electrónico |
| activo | BOOL | NN | Baja lógica (RN-08) |
| ultimo_acceso | DATETIME | | Último inicio de sesión |
| es_superusuario | BOOL | NN | Cuenta técnica con todos los permisos |
| es_personal_admin | BOOL | NN | Puede entrar al panel técnico `/admin` |
| fecha_alta | DATETIME | NN | Fecha de creación de la cuenta |

Tablas intermedias de Django: `usuario_grupo` y `usuario_permiso` (no usadas por el RBAC del sistema, que se basa en `rol`).

### TIPO_HABITACION
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| nombre | VARCHAR(50) | UK, NN | Sencilla, Doble, Suite… |
| capacidad | SMALLINT UNSIGNED | NN, ≥ 1 | Personas máximas |
| tarifa_noche | DECIMAL(10,2) | NN, ≥ 0 | Tarifa vigente |
| descripcion | VARCHAR(255) | | |
| activo | BOOL | NN | Inactivo ⇒ sus habitaciones no se ofrecen |

### HABITACION
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| tipo_id | BIGINT | FK→TIPO_HABITACION, NN, PROTECT | |
| numero | VARCHAR(10) | UK, NN | |
| piso | SMALLINT | NN | |
| estado | VARCHAR(15) | NN, {DISPONIBLE, OCUPADA, LIMPIEZA, MANTENIMIENTO} | Estado físico |
| activa | BOOL | NN | Baja lógica |

### HUESPED
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| nombres, apellidos | VARCHAR(100) | NN | |
| documento_identificacion | VARCHAR(30) | UK, NN | DPI/pasaporte normalizado (mayúsculas, sin espacios) |
| telefono | VARCHAR(30) | | |
| email | VARCHAR(254) | | |
| nacionalidad | VARCHAR(60) | | |
| direccion | VARCHAR(255) | | |
| fecha_registro | DATETIME | NN | Automático |

### RESERVA
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| codigo | VARCHAR(16) | UK, NN | `R-AAMM-XXXXX` |
| huesped_id | BIGINT | FK→HUESPED, NN, PROTECT | |
| habitacion_id | BIGINT | FK→HABITACION, NN, PROTECT | |
| usuario_id | BIGINT | FK→USUARIO, NN, PROTECT | Quién registró |
| fecha_entrada, fecha_salida | DATE | NN, CHECK salida > entrada | Rango `[entrada, salida)` |
| num_personas | SMALLINT UNSIGNED | NN, ≥ 1 | |
| tarifa_noche | DECIMAL(10,2) | NN | Tarifa pactada (copia) |
| total_estimado | DECIMAL(12,2) | NN | noches × tarifa |
| estado | VARCHAR(12) | NN, {PENDIENTE, CONFIRMADA, CANCELADA, COMPLETADA} | |
| fecha_creacion | DATETIME | NN | |
| observaciones | TEXT | | Incluye motivo de cancelación |
| fecha_cancelacion | DATETIME | | Auditoría |
| cancelada_por_id | BIGINT | FK→USUARIO | Auditoría |

Índice `idx_reserva_rango (habitacion_id, fecha_entrada, fecha_salida)` para la consulta de traslapes.

### ESTANCIA
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| reserva_id | BIGINT | FK→RESERVA, UK, NN | Una estancia por reserva |
| checkin_real | DATETIME | NN | |
| checkout_real | DATETIME | | |
| estado | VARCHAR(10) | NN, {EN_CURSO, FINALIZADA} | |
| usuario_checkin_id, usuario_checkout_id | BIGINT | FK→USUARIO | Auditoría |

### FACTURA
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| numero_factura | VARCHAR(20) | UK, NN | `F-00000001` |
| estancia_id | BIGINT | FK→ESTANCIA, NN, PROTECT | |
| usuario_id | BIGINT | FK→USUARIO, NN | Quién emitió |
| fecha_emision | DATETIME | NN | |
| nit_cliente | VARCHAR(20) | NN, def. 'CF' | |
| nombre_cliente | VARCHAR(150) | NN | |
| subtotal, impuesto, total | DECIMAL(12,2) | NN | total = subtotal + impuesto |
| metodo_pago | VARCHAR(15) | NN, {EFECTIVO, TARJETA, TRANSFERENCIA} | |
| estado | VARCHAR(10) | NN, {EMITIDA, PAGADA, ANULADA} | |
| anulada_por_id | BIGINT | FK→USUARIO | Auditoría |
| fecha_anulacion | DATETIME | | Auditoría |
| motivo_anulacion | VARCHAR(255) | | Auditoría |

Índice `idx_factura_fecha_estado (fecha_emision, estado)` para reportes.

### DETALLE_FACTURA
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| factura_id | BIGINT | FK→FACTURA, NN, CASCADE | |
| concepto | VARCHAR(150) | NN | |
| cantidad | INT UNSIGNED | NN, ≥ 1 | |
| precio_unitario | DECIMAL(10,2) | NN, ≥ 0 | |
| subtotal | DECIMAL(12,2) | NN | cantidad × precio |

### PAGO_TARJETA
Datos del voucher del POS cuando la factura se cobra con tarjeta (HU-08). Una factura tiene como máximo un pago con tarjeta.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| id | BIGINT | PK | |
| factura_id | BIGINT | FK→FACTURA, UK, NN | Factura que se pagó |
| procesador | VARCHAR(40) | NN | Banco o procesador (BAC Credomatic, Visanet…) |
| marca | VARCHAR(12) | NN, {VISA, MASTERCARD, AMEX, OTRA} | Franquicia de la tarjeta |
| tipo | VARCHAR(8) | NN, {CREDITO, DEBITO} | |
| ultimos_digitos | VARCHAR(4) | NN, exactamente 4 dígitos | Únicos dígitos que se guardan (PCI DSS) |
| numero_autorizacion | VARCHAR(12) | NN, 4–12 alfanuméricos, índice | Campo «AUTO.» del voucher |
| referencia | VARCHAR(20) | solo dígitos | Campo «REF.» del voucher |
| terminal_id | VARCHAR(16) | | Campo «TERMINAL ID» del POS |
| monto | DECIMAL(12,2) | NN, = factura.total | Monto cobrado; se valida contra el total |
| fecha_transaccion | DATETIME | NN | Fecha y hora impresas en el voucher |
| aid, tc | VARCHAR(32) | | Datos opcionales del chip EMV |
| registrado_por_id | BIGINT | FK→USUARIO, NN | Cajero que registró el cobro |
| fecha_registro | DATETIME | NN | |

**Seguridad:** el sistema **nunca** almacena el número completo de la tarjeta, la fecha de vencimiento ni el CVV. Si alguien intenta escribir el número completo, el formulario lo rechaza.

## 4. Integridad referencial y borrado

- Todas las FK de negocio usan **PROTECT**: no se puede borrar un huésped con reservas, una habitación con historial, etc. (RN-08). Las bajas son lógicas (`habitacion.activa`, `tipo_habitacion.activo`, `usuario.activo`).
- `Factura.delete()` está bloqueado en el modelo y en el panel técnico; la única salida es anular.

## 5. Normalización

El esquema está en **3FN**. Desnormalizaciones deliberadas:
- `reserva.tarifa_noche` y `reserva.total_estimado`: instantánea histórica de precio (ADR-05).
- `factura.subtotal/impuesto/total` y `detalle_factura.subtotal`: el documento fiscal debe ser inmutable aunque cambien tasas o tarifas.

## 6. Trazabilidad con el ER del análisis

| Análisis | Implementación | Motivo |
|---|---|---|
| `id_rol`, `id_usuario`… | `id` | Convención del ORM; mismo significado. |
| `USUARIO.activo`, `ultimo_acceso` | mismas columnas (`activo`, `ultimo_acceso`) | En Python se llaman `is_active` y `last_login` porque Django los requiere; en la BD se mapean con `db_column`. |
| — | `RESERVA.codigo`, `tarifa_noche`, `total_estimado`, auditoría de cancelación | Requeridos por HU-04, HU-05, HU-10. |
| — | `FACTURA.nit_cliente`, `nombre_cliente`, auditoría de anulación | Requeridos por HU-09 y práctica fiscal guatemalteca. |
| — | `ESTANCIA.usuario_checkin/checkout` | No repudio (RNF-04). |
| — | `SECUENCIA` | Correlativo seguro (RF-31). |

## 7. Tablas internas del framework

Además de las 11 tablas del sistema, Django crea tablas propias que **conservan su nombre en inglés** porque pertenecen al framework y renombrarlas rompería sus actualizaciones:

| Tabla | Uso |
|---|---|
| `django_migrations` | Historial de migraciones aplicadas |
| `django_session` | Sesiones de usuario (HU-01) |
| `django_content_type`, `auth_permission`, `auth_group` | Catálogo de modelos y permisos técnicos del panel `/admin` |
| `django_admin_log` | Bitácora de cambios hechos desde `/admin` |

