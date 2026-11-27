# 01 · Especificación de Requisitos de Software (ERS)

**Sistema de Gestión Hotelera (SGH)** · Versión 1.1 · Estructura basada en ISO/IEC/IEEE 29148:2018

| Versión | Fecha | Descripción |
|---|---|---|
| 0.1 | 28/08/2026 | Análisis inicial: actores, historias de usuario, casos de uso, modelos (entrega Grupo 2) |
| 1.0 | 21/11/2026 | Requisitos refinados con la implementación: RF/RNF numerados, reglas de negocio, trazabilidad |
| 1.1 | 27/11/2026 | Base de datos MySQL con nombres en español, registro del voucher en pagos con tarjeta (RF-45, RN-10) |

---

## 1. Introducción

### 1.1 Propósito
Este documento define de forma verificable qué debe hacer el SGH y con qué atributos de calidad. Está dirigido al equipo de desarrollo, al catedrático evaluador y a los usuarios clave del hotel (recepción, caja y gerencia).

### 1.2 Alcance
El SGH es una aplicación web interna que cubre el ciclo completo de un huésped: registro, consulta de disponibilidad, reserva, ingreso (check-in), salida (check-out) y facturación, más la administración del inventario de habitaciones, tarifas, usuarios y reportes de ocupación e ingresos.

**Fuera de alcance (v1.0):** reservas en línea por parte del huésped, integración con OTAs (Booking, Expedia), facturación electrónica FEL ante la SAT, pasarela de pagos, punto de venta de restaurante e inventario de insumos.

### 1.3 Definiciones y acrónimos

| Término | Definición |
|---|---|
| Reserva | Solicitud de alojamiento de un huésped para una habitación y un rango de fechas. |
| Estancia | Ocupación real derivada de una reserva; inicia con el check-in y termina con el check-out. |
| Noche | Unidad de cobro. Una reserva del 10 al 12 son 2 noches. |
| Rango de fechas | Intervalo semiabierto `[entrada, salida)`: la fecha de salida no se cuenta como noche ocupada. |
| Traslape | Dos rangos se traslapan si `entrada₁ < salida₂` y `salida₁ > entrada₂`. |
| Factura vigente | Factura en estado *Emitida* o *Pagada* (no *Anulada*). |
| RBAC | Control de acceso basado en roles. |
| HU / CU / RF / RNF / RN | Historia de usuario / Caso de uso / Requisito funcional / Requisito no funcional / Regla de negocio. |
| POS | Terminal punto de venta del banco que procesa el cobro con tarjeta e imprime el voucher. |
| Voucher | Comprobante impreso por el POS con la autorización, referencia y monto del cobro con tarjeta. |
| PCI DSS | Estándar de seguridad de la industria de tarjetas de pago. |

### 1.4 Referencias
- Documento de análisis “Tarea Grupo 2 — Sistema de Gestión Hotelera” (28/08/2026).
- ISO/IEC/IEEE 29148:2018 — Requirements engineering.
- ISO/IEC 25010:2023 — Modelo de calidad del producto.
- OWASP Top 10 (2021).
- PCI DSS v4.0 — Payment Card Industry Data Security Standard.

---

## 2. Descripción general

### 2.1 Perspectiva del producto
Sistema independiente, accedido mediante navegador desde las estaciones del hotel. Arquitectura cliente-servidor: servidor de aplicaciones Django y base de datos MySQL 8 (ver [03_arquitectura.md](03_arquitectura.md)).

### 2.2 Actores y clases de usuario

| Actor | Responsabilidad | Frecuencia de uso |
|---|---|---|
| Recepcionista | Registra huéspedes y reservas, consulta disponibilidad y realiza check-in y check-out. | Continua, todo el turno |
| Personal de caja | Emite y controla las facturas y registra el método de pago. | Varias veces por turno |
| Administrador / Gerente | Gestiona habitaciones, tarifas y usuarios; consulta reportes de ocupación e ingresos. | Diaria / semanal |

### 2.3 Entorno operativo
- Servidor: Windows Server o Linux con Python ≥ 3.12 y MySQL 8.x.
- Cliente: navegador moderno (Chrome, Edge, Firefox) con resolución mínima de 1280×720; la interfaz es adaptable a tabletas.

### 2.4 Restricciones de diseño
- **R-01** Lenguaje Python y framework Django (definido en el análisis, sección 4).
- **R-02** Base de datos relacional MySQL (definido en el análisis, sección 5).
- **R-03** Interfaz en español; moneda quetzal (Q); zona horaria America/Guatemala.

### 2.5 Supuestos y dependencias
- El hotel cuenta con red local y un servidor disponible durante el horario de operación.
- La facturación del sistema es un comprobante interno; la integración con FEL/SAT se abordará en una versión posterior.
- El IVA aplicable es 12 % y se suma al subtotal (configurable con `HOTEL_TASA_IMPUESTO`).

---

## 3. Requisitos funcionales

Prioridad según MoSCoW: **M** = Must (obligatorio), **S** = Should (deseable).

### 3.1 Seguridad y usuarios

| ID | Requisito | HU | Prior. |
|---|---|---|---|
| RF-01 | El sistema debe autenticar usuarios mediante nombre de usuario y contraseña. | HU-01 | M |
| RF-02 | Ante credenciales inválidas o usuario inactivo, el sistema debe mostrar un único mensaje genérico que no revele qué dato falló. | HU-01 | M |
| RF-03 | El sistema debe almacenar las contraseñas únicamente como hash con sal (PBKDF2-SHA256). | HU-01 | M |
| RF-04 | Tras iniciar sesión, el sistema debe mostrar un panel y un menú con solo las funciones permitidas al rol. | HU-01 | M |
| RF-05 | El sistema debe impedir (HTTP 403) el acceso a cualquier función no autorizada para el rol, aunque se escriba la URL directamente. | HU-01 | M |
| RF-06 | El administrador debe poder crear usuarios con exactamente un rol, nombre de usuario único y contraseña que cumpla la política. | HU-12 | M |
| RF-07 | El administrador debe poder activar/desactivar usuarios sin borrarlos; un usuario desactivado pierde su sesión de inmediato. | HU-12 | M |
| RF-08 | Un cambio de rol debe aplicarse en la siguiente petición del usuario afectado, sin cerrar sesión. | HU-12 | M |
| RF-09 | El administrador debe poder restablecer la contraseña de un usuario. | HU-12 | S |

### 3.2 Huéspedes

| ID | Requisito | HU | Prior. |
|---|---|---|---|
| RF-10 | El recepcionista debe poder registrar huéspedes con nombres, apellidos y documento (obligatorios) y teléfono, correo, nacionalidad y dirección (opcionales). | HU-02 | M |
| RF-11 | El sistema debe rechazar un huésped cuyo documento normalizado (sin espacios, mayúsculas) ya exista. | HU-02 | M |
| RF-12 | El recepcionista debe poder buscar huéspedes por nombre, apellido o documento y editar sus datos. | HU-02 | M |
| RF-13 | El sistema debe mostrar el historial de reservas de cada huésped. | HU-02 | S |

### 3.3 Disponibilidad y reservas

| ID | Requisito | HU | Prior. |
|---|---|---|---|
| RF-14 | El sistema debe listar las habitaciones sin reservas vigentes traslapadas en un rango de fechas, con capacidad ≥ al número de personas y, opcionalmente, de un tipo dado. | HU-03 | M |
| RF-15 | Cada resultado debe mostrar número, piso, tipo, capacidad, tarifa por noche y total estimado. | HU-03 | M |
| RF-16 | Las habitaciones inactivas o en *Mantenimiento* no deben aparecer como disponibles. | HU-03, HU-10 | M |
| RF-17 | El sistema debe crear reservas asignando huésped, habitación, fechas y número de personas, y generar un código único (`R-AAMM-XXXXX`). | HU-04 | M |
| RF-18 | La reserva solo se guarda si la habitación sigue disponible en el momento de confirmar (control de concurrencia). | HU-04 | M |
| RF-19 | El sistema debe calcular el total estimado = noches × tarifa vigente del tipo, y conservar esa tarifa en la reserva. | HU-04, HU-10 | M |
| RF-20 | La reserva se crea *Confirmada* por defecto; opcionalmente puede quedar *Pendiente* y confirmarse después. | HU-04 | S |
| RF-21 | El recepcionista debe poder modificar fechas, habitación, personas u observaciones de reservas *Pendientes* o *Confirmadas* sin check-in, revalidando la disponibilidad. | HU-05 | M |
| RF-22 | El recepcionista debe poder cancelar reservas *Pendientes* o *Confirmadas* indicando un motivo; la reserva se conserva como *Cancelada* y la habitación queda libre. | HU-05 | M |

### 3.4 Estancias

| ID | Requisito | HU | Prior. |
|---|---|---|---|
| RF-23 | El check-in solo se permite para reservas *Confirmadas*, sin check-in previo, cuya fecha de entrada sea hoy o anterior y cuya salida sea posterior a hoy. | HU-06 | M |
| RF-24 | Si la habitación no está *Disponible* (p. ej. en *Limpieza*), el check-in se rechaza indicando el estado actual. | HU-06 | M |
| RF-25 | El check-in registra fecha y hora real, el usuario y cambia la habitación a *Ocupada*. | HU-06 | M |
| RF-26 | El check-out registra fecha y hora real, finaliza la estancia, completa la reserva y pasa la habitación a *Limpieza*. | HU-07 | M |
| RF-27 | El check-out muestra el resumen: noches reales (mínimo 1), tarifa, subtotal, impuesto y total. | HU-07 | M |
| RF-28 | No se permite check-out de una estancia ya finalizada. | HU-07 | M |
| RF-29 | Recepción y administración deben poder marcar una habitación en *Limpieza* como *Disponible* desde el tablero. | HU-07 | S |

### 3.5 Facturación

| ID | Requisito | HU | Prior. |
|---|---|---|---|
| RF-30 | Caja debe ver la lista de estancias finalizadas pendientes de facturar. | HU-08 | M |
| RF-31 | La factura se genera con número correlativo único `F-00000001`, sin huecos por concurrencia. | HU-08 | M |
| RF-32 | La factura incluye el detalle de conceptos (hospedaje y cargos adicionales opcionales), subtotal, impuesto y total. | HU-08 | M |
| RF-33 | Se elige el método de pago: efectivo, tarjeta o transferencia; la factura queda *Pagada* o *Emitida* (cobro posterior). | HU-08 | M |
| RF-34 | Una estancia no puede tener más de una factura vigente. | HU-08 | M |
| RF-35 | La factura se puede imprimir desde el navegador con formato de comprobante. | HU-08 | M |
| RF-45 | Al cobrar con tarjeta, caja registra los datos del voucher del POS (procesador, marca, tipo, últimos 4 dígitos, autorización, referencia, terminal, monto y fecha); el monto debe coincidir con el total y la factura se puede buscar por autorización o referencia. | HU-08 | M |
| RF-36 | Caja y administración deben poder buscar facturas por número, huésped/cliente/NIT y rango de fechas, y filtrarlas por estado. | HU-09 | M |
| RF-37 | Anular una factura requiere motivo y confirmación explícita, y registra usuario y fecha; la factura nunca se elimina. | HU-09 | M |

### 3.6 Administración y reportes

| ID | Requisito | HU | Prior. |
|---|---|---|---|
| RF-38 | El administrador debe poder crear, editar y desactivar tipos de habitación (nombre único, capacidad, tarifa) y habitaciones (número único, piso, tipo, estado). | HU-10 | M |
| RF-39 | Cambiar la tarifa de un tipo no altera reservas existentes. | HU-10 | M |
| RF-40 | Solo el administrador puede poner o quitar una habitación de *Mantenimiento*. | HU-10 | M |
| RF-41 | El reporte de ocupación muestra el % de noches ocupadas frente a las disponibles, por día y por tipo, para un rango de hasta un año. | HU-11 | M |
| RF-42 | El reporte de ingresos suma las facturas *Pagadas* del período, desglosado por método de pago, e informa las anuladas (excluidas) y las pendientes de cobro. | HU-11 | M |
| RF-43 | Los reportes se pueden imprimir y exportar a CSV (compatible con Excel). | HU-11 | M |
| RF-44 | Solo el rol Administrador accede a los reportes. | HU-11 | M |

---

## 4. Reglas de negocio

| ID | Regla |
|---|---|
| RN-01 | Una habitación no puede tener dos reservas vigentes (Pendiente/Confirmada) con rangos traslapados. |
| RN-02 | La fecha de salida debe ser posterior a la de entrada; no se crean reservas con entrada en el pasado. |
| RN-03 | El número de personas no puede exceder la capacidad del tipo de habitación. |
| RN-04 | La tarifa de una reserva se fija al crearla. Solo se recalcula si al modificarla cambia el **tipo** de habitación. |
| RN-05 | Se cobra por noches reales de estancia, con un mínimo de una noche. |
| RN-06 | Impuesto = subtotal × 12 % (IVA), redondeado a 2 decimales. Total = subtotal + impuesto. |
| RN-07 | Transiciones válidas de una habitación: Disponible→{Ocupada, Limpieza, Mantenimiento}; Ocupada→Limpieza; Limpieza→{Disponible, Mantenimiento}; Mantenimiento→{Disponible, Limpieza}. *Ocupada* solo se alcanza mediante check-in. |
| RN-08 | Los registros con valor contable o de auditoría (reservas, estancias, facturas) no se eliminan: cambian de estado. |
| RN-09 | Los reportes de ingresos excluyen facturas anuladas. |
| RN-10 | De una tarjeta solo se almacenan los últimos 4 dígitos; nunca el número completo, la fecha de vencimiento ni el CVV (PCI DSS). |

---

## 5. Requisitos no funcionales (ISO/IEC 25010)

| ID | Característica | Requisito | Verificación |
|---|---|---|---|
| RNF-01 | Seguridad – confidencialidad | Contraseñas con PBKDF2-SHA256 (1 000 000 de iteraciones, valor por defecto de Django 5.2); política: mínimo 8 caracteres, no comunes, no solo numéricas, no similares al usuario. | Prueba `test_contrasena_almacenada_como_hash` |
| RNF-02 | Seguridad – integridad | Protección CSRF en todo formulario POST; toda acción que modifica datos usa POST. Consultas parametrizadas vía ORM (sin SQL concatenado). | Revisión de código |
| RNF-03 | Seguridad – autenticidad | Sesión con expiración de 8 h y al cerrar el navegador; cookies `Secure` en producción. | Configuración `settings.py` |
| RNF-04 | Seguridad – no repudio | Reservas, check-in/out, facturas y anulaciones registran el usuario responsable y la fecha/hora. Bitácora de eventos en el log `sgh.*`. | Pruebas HU-05, HU-09 |
| RNF-05 | Fiabilidad – integridad de datos | Cada operación de negocio se ejecuta en una transacción atómica; las filas críticas se bloquean (`SELECT … FOR UPDATE`) para evitar doble reserva o numeración duplicada. | Pruebas HU-04, HU-08 |
| RNF-06 | Eficiencia | Las pantallas operativas deben responder en < 1 s con 100 habitaciones y 50 000 reservas (índices `idx_reserva_rango`, `idx_factura_fecha_estado`). | Prueba de carga (pendiente, ver plan) |
| RNF-07 | Usabilidad | Interfaz en español, adaptable (Bootstrap 5), mensajes de error en lenguaje del negocio, estados con código de colores consistente. | Prueba de aceptación |
| RNF-08 | Mantenibilidad | Separación en módulos por subdominio y capa de servicios; reglas de negocio cubiertas por pruebas automatizadas. | 78 pruebas, ver [06](06_plan_pruebas.md) |
| RNF-09 | Portabilidad | Configuración por variables de entorno (12-factor); motor de BD intercambiable MySQL/SQLite sin cambios de código. | Manual de instalación |
| RNF-10 | Disponibilidad | Operación en horario 24/7 del hotel; respaldo diario de la base de datos (`mysqldump`) con retención de 30 días. | Procedimiento en [08](08_manual_instalacion.md) |

---

## 6. Requisitos de interfaz

- **Usuario:** aplicación web con menú lateral por rol; facturas y reportes con hoja de estilo de impresión.
- **Software:** MySQL 8 vía PyMySQL; exportación CSV UTF-8 con BOM para Excel.
- **Hardware:** impresora estándar del sistema operativo para facturas y reportes.
