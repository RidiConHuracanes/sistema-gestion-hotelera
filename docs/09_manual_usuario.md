# 09 · Manual de usuario

Las pantallas de este manual se tomaron con los datos de demostración (`seed_demo`); los nombres y números que aparecen son ficticios.

## Acceso
1. Abra el sistema en el navegador e ingrese su **usuario** y **contraseña**.
2. Verá un **panel** y un **menú lateral** con solo las opciones de su rol. Si abre una opción que no le corresponde, verá «Acceso denegado».
3. Para salir use **Salir** (arriba a la derecha). La sesión vence al cerrar el navegador o tras 8 horas.

![Pantalla de inicio de sesión](img/01_login.png)


**Colores de estado:** verde = disponible / pagada / completada · rojo = ocupada / anulada · amarillo = limpieza / pendiente / emitida · gris = mantenimiento / cancelada · celeste = confirmada.

![Panel principal del administrador](img/02_panel_admin.png)


---

## Recepcionista

### Registrar o buscar un huésped
**Huéspedes → Registrar huésped.** Nombres, apellidos y documento son obligatorios. Si el documento ya existe, el sistema lo avisa: búsquelo con el cuadro de búsqueda (nombre o documento). En la ficha del huésped verá su historial y el botón **Nueva reserva**.

### Consultar disponibilidad y reservar
1. **Disponibilidad**: indique entrada, salida, personas y (opcional) tipo → **Buscar**.
2. En la habitación elegida pulse **Reservar**.
3. Seleccione el huésped (o **Registrar huésped nuevo**), agregue observaciones y **Guardar reserva**.
4. Se mostrará el código de reserva (p. ej. `R-2611-HA4VP`).

![Consulta de disponibilidad con resultados](img/04_disponibilidad.png)


> Si desmarca «Confirmar reserva de inmediato», queda **Pendiente**; podrá confirmarla después desde el detalle. Ambas bloquean la habitación.

### Modificar o cancelar
Abra la reserva (**Reservas**, buscando por código, huésped o habitación) → **Modificar** o **Cancelar reserva** (indique el motivo). Solo es posible antes del check-in.

![Listado de reservas con filtros por estado](img/05_reservas.png)

![Detalle de una reserva confirmada](img/06_reserva_detalle.png)


### Check-in
En el **Panel** (llegadas de hoy) o en **Estancias**, pulse **Check-in**. Si la habitación está en limpieza o mantenimiento, el sistema le indicará el motivo; márquela como lista en el **Tablero** cuando corresponda.

![Llegadas pendientes y estancias en curso](img/07_estancias.png)


### Check-out
**Estancias → Check-out** en la estancia en curso. Revise el resumen (noches, tarifa, IVA, total) y pulse **Confirmar check-out**. La habitación pasa a *Limpieza* y la cuenta queda en caja.

![Resumen de check-out](img/08_checkout.png)


### Tablero de habitaciones
Vista por piso del estado de cada habitación. Use **Marcar lista** cuando limpieza termine.

![Tablero de habitaciones por piso](img/03_tablero.png)


---

## Personal de caja

### Emitir factura
1. **Caja: por facturar** muestra las estancias con check-out sin factura.
2. **Emitir factura**: verifique NIT (por defecto CF) y nombre, elija método de pago y agregue cargos adicionales si los hay (minibar, lavandería…).
3. Deje marcado **Pago recibido** si ya cobró; si no, la factura queda *Emitida* y luego use **Registrar pago**.
4. **Imprimir** para entregar el comprobante.

![Cuentas pendientes de facturar](img/09_pendientes.png)


### Cobro con tarjeta (voucher del POS)
Al elegir **Tarjeta** con *Pago recibido* aparece el recuadro **Datos del voucher**. Cópielos del voucher que imprime el POS:

| En el voucher | Campo en el sistema |
|---|---|
| Logo / banco (BAC Credomatic, Visanet…) | Banco / procesador |
| VISA, MASTERCARD… y CREDITO / DEBITO | Marca y Tipo |
| `************1234` | Últimos 4 dígitos → `1234` |
| `AUTO.` | Número de autorización |
| `REF.` | Referencia |
| `TERMINAL ID` | Terminal (POS) |
| `VENTA Q…` | Monto del voucher |
| Fecha y hora | Fecha y hora del voucher |
| `AID` y `TC` | Datos del chip (opcionales) |

- El **monto** se llena solo con el total; si no coincide con lo cobrado, el sistema no emite la factura (revise el cobro).
- **Nunca** escriba el número completo de la tarjeta ni el CVV: el sistema solo acepta los últimos 4 dígitos.
- Si la factura quedó *Emitida*, al pulsar **Registrar pago** y elegir Tarjeta se piden los mismos datos.

![Emisión de factura con los datos del voucher de tarjeta](img/10_emitir_tarjeta.png)

![Factura pagada con tarjeta, con el voucher enmascarado](img/11_factura_tarjeta.png)


### Consultar y anular
**Facturas**: busque por número, cliente/huésped/NIT, número de autorización o referencia del voucher, fechas o estado. Para anular abra la factura → **Anular**, escriba el motivo y marque la confirmación. La factura no se borra; la estancia vuelve a «por facturar» para emitir la correcta.

![Consulta de facturas; la anulada aparece tachada](img/12_facturas.png)


---

## Administrador / Gerente

### Tipos, tarifas y habitaciones
- **Tipos y tarifas**: cree o edite tipos (nombre, capacidad, tarifa). Un cambio de tarifa solo aplica a reservas nuevas.
- **Habitaciones**: alta con número, piso y tipo; desmarque **Activa** para darla de baja sin perder historial.
- **Tablero**: botón **Mantenimiento** para retirar una habitación de la venta y **Habilitar** para devolverla.

![Inventario de habitaciones](img/16_habitaciones.png)


### Reportes
**Reportes → Ocupación / Ingresos**, elija el rango y pulse **Generar**. Puede **Imprimir** o **Exportar CSV** (se abre en Excel).
- *Ocupación* = noches ocupadas ÷ (habitaciones activas × días).
- *Ingresos* = suma de facturas pagadas; las anuladas se muestran aparte y no suman.

![Reporte de ocupación](img/13_ocupacion.png)

![Reporte de ingresos por método de pago](img/14_ingresos.png)


### Usuarios
**Usuarios → Nuevo usuario** (usuario, nombre, correo, rol y contraseña). Desde **Editar** puede cambiar el rol o desactivar la cuenta (efecto inmediato) y desde **Contraseña** restablecerla.

![Gestión de usuarios](img/15_usuarios.png)


---

## Preguntas frecuentes
- **«La habitación ya no está disponible» al guardar:** otro usuario la reservó mientras usted llenaba el formulario. Vuelva a consultar disponibilidad.
- **No aparece el botón Check-in:** la reserva está pendiente, ya tiene check-in o su fecha de entrada es futura.
- **Me equivoqué en una factura:** anúlela con motivo y emita una nueva desde «Caja: por facturar».
