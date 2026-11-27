# 02 · Especificación de casos de uso

Cada caso de uso (CU) agrupa el flujo completo de una historia de usuario (HU). Los identificadores de requisitos (RF/RN) remiten a la [ERS](01_ERS.md).

## Diagrama general

```mermaid
flowchart LR
    REC["👤 Recepcionista"]
    CAJ["👤 Personal de caja"]
    ADM["👤 Administrador"]

    subgraph SGH [Sistema de Gestión Hotelera]
        CU01([CU-01 Iniciar sesión])
        CU02([CU-02 Registrar huésped])
        CU03([CU-03 Consultar disponibilidad])
        CU04([CU-04 Crear reserva])
        CU05([CU-05 Modificar / cancelar reserva])
        CU06([CU-06 Check-in])
        CU07([CU-07 Check-out])
        CU08([CU-08 Emitir factura])
        CU09([CU-09 Consultar / anular factura])
        CU10([CU-10 Habitaciones y tarifas])
        CU11([CU-11 Reportes])
        CU12([CU-12 Usuarios y roles])
    end

    REC --- CU01 & CU02 & CU03 & CU04 & CU05 & CU06 & CU07
    CAJ --- CU01 & CU08 & CU09
    CU01 & CU03 & CU09 & CU10 & CU11 & CU12 --- ADM

    CU04 -. include .-> CU02
    CU04 -. include .-> CU03
    CU05 -. include .-> CU03
    CU07 -. include .-> CU08
```

> Nota sobre CU-07 «incluye» CU-08: el check-out deja la cuenta lista para caja; la emisión la ejecuta el personal de caja (separación de funciones entre quien registra la salida y quien cobra).

---

## CU-01 · Iniciar sesión

| Campo | Descripción |
|---|---|
| Actores | Recepcionista, Personal de caja, Administrador |
| HU / Requisitos | HU-01 · RF-01 a RF-05 |
| Precondición | El usuario existe y tiene un rol asignado. |
| Postcondición | Sesión creada; se muestra el panel y el menú del rol. |

**Flujo principal**
1. El usuario abre el sistema; el sistema muestra el formulario de acceso.
2. El usuario ingresa usuario y contraseña.
3. El sistema valida las credenciales contra el hash almacenado y que el usuario esté activo.
4. El sistema crea la sesión, registra el último acceso y muestra el panel según el rol.

**Flujos alternos**
- 3a. Credenciales inválidas o usuario inactivo → mensaje genérico «Usuario o contraseña incorrectos, o el usuario está inactivo»; vuelve al paso 2.
- \*a. El usuario intenta abrir una función fuera de su rol → el sistema responde «Acceso denegado» (403).

---

## CU-02 · Registrar huésped

| Campo | Descripción |
|---|---|
| Actor | Recepcionista |
| HU / Requisitos | HU-02 · RF-10 a RF-13 |
| Precondición | Sesión iniciada con rol Recepcionista. |
| Postcondición | Huésped registrado y disponible para reservas. |

**Flujo principal**
1. El recepcionista elige «Registrar huésped».
2. Ingresa nombres, apellidos, documento y, opcionalmente, contacto, nacionalidad y dirección.
3. El sistema normaliza el documento y verifica que no exista.
4. El sistema guarda el huésped y muestra su ficha con el historial de reservas.

**Flujos alternos**
- 3a. Documento duplicado → «Ya existe un huésped registrado con este documento»; no se guarda.
- 2a. Faltan campos obligatorios → se señalan en el formulario.
- 1a. Buscar huésped: el recepcionista escribe nombre o documento y el sistema lista coincidencias; desde la ficha puede editar.

---

## CU-03 · Consultar disponibilidad

| Campo | Descripción |
|---|---|
| Actores | Recepcionista, Administrador |
| HU / Requisitos | HU-03 · RF-14 a RF-16 · RN-01 |
| Precondición | Sesión iniciada. |
| Postcondición | Ninguna (consulta). |

**Flujo principal**
1. El actor indica fecha de entrada, salida, número de personas y, opcionalmente, tipo.
2. El sistema valida que la salida sea posterior a la entrada.
3. El sistema obtiene las habitaciones activas, fuera de mantenimiento, con capacidad suficiente y sin reservas vigentes traslapadas.
4. El sistema muestra número, piso, tipo, capacidad, tarifa y total estimado, con la opción «Reservar» (solo recepcionista).

**Flujos alternos**
- 3a. No hay resultados → «No hay habitaciones disponibles con esos criterios».

---

## CU-04 · Crear reserva (incluye CU-02 y CU-03)

| Campo | Descripción |
|---|---|
| Actor | Recepcionista |
| HU / Requisitos | HU-04 · RF-17 a RF-20 · RN-01 a RN-04 |
| Precondición | El huésped existe (o se registra mediante CU-02); se consultó disponibilidad (CU-03). |
| Postcondición | Reserva *Confirmada* (o *Pendiente*) con código único; la habitación deja de estar disponible en ese rango. |

**Flujo principal**
1. Desde CU-03 el recepcionista elige «Reservar» en una habitación.
2. El sistema precarga habitación, fechas y personas; el recepcionista selecciona el huésped y agrega observaciones.
3. El recepcionista confirma.
4. El sistema, dentro de una transacción, bloquea la fila de la habitación y vuelve a verificar capacidad y disponibilidad.
5. El sistema fija la tarifa vigente, calcula el total estimado, genera el código y guarda la reserva *Confirmada*.
6. El sistema muestra el detalle de la reserva.

**Flujos alternos**
- 2a. El huésped no existe → «Registrar huésped nuevo» (CU-02) y retorna al formulario con el huésped seleccionado.
- 4a. Otro usuario reservó la habitación en el intervalo → «La habitación … ya no está disponible»; no se guarda.
- 4b. Personas > capacidad → mensaje con la capacidad máxima.
- 3a. Fechas inválidas (salida ≤ entrada o entrada pasada) → mensaje y no se guarda.
- 3b. El recepcionista desmarca «Confirmar de inmediato» → la reserva queda *Pendiente* (bloquea igualmente la habitación).

---

## CU-05 · Modificar / cancelar reserva (incluye CU-03)

| Campo | Descripción |
|---|---|
| Actor | Recepcionista |
| HU / Requisitos | HU-05 · RF-21, RF-22 · RN-04, RN-08 |
| Precondición | Reserva en estado *Pendiente* o *Confirmada* y sin check-in. |
| Postcondición | Reserva actualizada, o *Cancelada* con la habitación liberada. |

**Flujo principal (modificar)**
1. El recepcionista abre la reserva y elige «Modificar».
2. Cambia fechas, habitación, personas u observaciones.
3. El sistema revalida la disponibilidad excluyendo la propia reserva (CU-03).
4. El sistema recalcula el total (manteniendo la tarifa pactada si el tipo no cambia) y guarda.

**Flujo alterno (cancelar)**
- 1a. El recepcionista elige «Cancelar reserva», escribe el motivo y confirma → el sistema registra estado *Cancelada*, usuario, fecha y motivo.

**Excepciones**
- La reserva ya tiene check-in, está *Cancelada* o *Completada* → «Esta reserva ya no puede modificarse».

---

## CU-06 · Realizar check-in

| Campo | Descripción |
|---|---|
| Actor | Recepcionista |
| HU / Requisitos | HU-06 · RF-23 a RF-25 |
| Precondición | Reserva *Confirmada* con fecha de entrada ≤ hoy < fecha de salida. |
| Postcondición | Estancia *En curso*; habitación *Ocupada*. |

**Flujo principal**
1. El recepcionista localiza la llegada en el panel o en «Estancias» y pulsa «Check-in».
2. El sistema verifica el estado de la reserva y que la habitación esté *Disponible*.
3. El sistema crea la estancia con fecha/hora real y usuario, y cambia la habitación a *Ocupada*.

**Flujos alternos**
- 2a. Habitación en *Limpieza* o *Mantenimiento* → «La habitación … no está lista: se encuentra en estado …»; no se completa.
- 2b. Reserva *Pendiente* → «Solo se permite check-in de reservas Confirmadas».
- 2c. Llegada anticipada → «El check-in está programado para el dd/mm/aaaa» (se debe modificar la reserva).

---

## CU-07 · Realizar check-out (incluye CU-08)

| Campo | Descripción |
|---|---|
| Actor | Recepcionista |
| HU / Requisitos | HU-07 · RF-26 a RF-29 · RN-05, RN-06 |
| Precondición | Estancia *En curso*. |
| Postcondición | Estancia *Finalizada*; reserva *Completada*; habitación en *Limpieza*; cuenta pendiente en caja. |

**Flujo principal**
1. El recepcionista elige «Check-out» de una estancia en curso.
2. El sistema muestra la cuenta preliminar: noches reales, tarifa, subtotal, IVA y total.
3. El recepcionista confirma.
4. El sistema registra la salida, finaliza estancia y reserva, y pasa la habitación a *Limpieza*.
5. El sistema muestra el resumen y deja la cuenta en «Caja: por facturar» (continúa en CU-08).

**Excepciones**
- 3a. La estancia ya fue finalizada → «La estancia ya fue finalizada».

---

## CU-08 · Emitir factura

| Campo | Descripción |
|---|---|
| Actor | Personal de caja |
| HU / Requisitos | HU-08 · RF-30 a RF-35, RF-45 · RN-06, RN-10 |
| Precondición | Estancia *Finalizada* sin factura vigente. |
| Postcondición | Factura *Pagada* (o *Emitida*) con número correlativo. |

**Flujo principal**
1. Caja abre «Caja: por facturar» y elige la estancia.
2. Ingresa NIT y nombre (por defecto «CF» y el nombre del huésped), método de pago y, si aplica, cargos adicionales.
3. Caja confirma.
4. El sistema bloquea la estancia, verifica que no haya factura vigente y obtiene el siguiente correlativo.
5. El sistema crea la factura con la línea de hospedaje y los cargos, calcula subtotal, IVA y total, y la muestra lista para imprimir.

**Flujos alternos**
- 2a. Pago no recibido aún → desmarcar «Pago recibido»: factura *Emitida*; luego «Registrar pago».
- 2b. Pago con tarjeta → caja copia los datos del voucher del POS (procesador, marca, tipo, últimos 4 dígitos, autorización, referencia, terminal, monto y fecha). Si el monto no coincide con el total, el sistema rechaza la emisión y no consume número de factura.
- 2c. Se escribe el número completo de la tarjeta → «escriba solo los últimos 4 dígitos» (RN-10).
- 4a. Ya existe factura vigente → «Esta estancia ya tiene una factura vigente».

---

## CU-09 · Consultar / anular factura

| Campo | Descripción |
|---|---|
| Actores | Personal de caja, Administrador |
| HU / Requisitos | HU-09 · RF-36, RF-37 · RN-08, RN-09 |
| Precondición | Sesión iniciada con rol autorizado. |
| Postcondición | (Anulación) factura *Anulada* con auditoría; deja de sumar en reportes y la estancia vuelve a «por facturar». |

**Flujo principal**
1. El actor busca por número, cliente/huésped/NIT, rango de fechas o estado.
2. Abre la factura; puede imprimirla.
3. (Opcional) Elige «Anular», escribe el motivo y marca la confirmación.
4. El sistema marca la factura *Anulada* con usuario, fecha y motivo.

**Excepciones**
- 3a. Sin motivo o sin confirmación → «Debe indicar el motivo y confirmar la anulación».

---

## CU-10 · Gestionar habitaciones y tarifas

| Campo | Descripción |
|---|---|
| Actor | Administrador |
| HU / Requisitos | HU-10 · RF-38 a RF-40 · RN-04, RN-07 |
| Postcondición | Inventario actualizado. |

**Flujo principal**
1. El administrador abre «Tipos y tarifas» y crea o edita un tipo (nombre, capacidad, tarifa).
2. Abre «Habitaciones» y crea o edita una habitación (número, piso, tipo, estado, activa).
3. El sistema valida unicidad del número y transiciones de estado válidas.

**Flujos alternos**
- 3a. Número duplicado → error en el campo.
- 1a. Mantenimiento: desde el tablero el administrador marca/quita *Mantenimiento*.

---

## CU-11 · Generar reportes de ocupación e ingresos

| Campo | Descripción |
|---|---|
| Actor | Administrador |
| HU / Requisitos | HU-11 · RF-41 a RF-44 |

**Flujo principal**
1. El administrador elige el reporte y el rango (por defecto, del 1 del mes a hoy).
2. El sistema calcula indicadores, desgloses y detalle.
3. El administrador imprime o exporta a CSV.

**Excepciones**
- 1a. Rango inválido o mayor a un año → mensaje de validación.

---

## CU-12 · Gestionar usuarios y roles

| Campo | Descripción |
|---|---|
| Actor | Administrador |
| HU / Requisitos | HU-12 · RF-06 a RF-09 |

**Flujo principal**
1. El administrador abre «Usuarios» y elige «Nuevo usuario».
2. Ingresa usuario, nombre, correo, rol y contraseña (dos veces).
3. El sistema valida unicidad y política de contraseñas y guarda.

**Flujos alternos**
- 1a. Editar: cambiar nombre, correo, rol o estado activo; el cambio aplica en la siguiente petición del usuario.
- 1b. Restablecer contraseña.
- 1c. Intentar desactivar su propio usuario → «No puede desactivar su propio usuario».
