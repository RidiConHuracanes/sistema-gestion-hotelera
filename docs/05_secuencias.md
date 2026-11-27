# 05 · Diagramas de secuencia

Secuencias de las historias centrales tal como están implementadas (nombres reales de vistas y servicios).

## 5.1 HU-01 · Iniciar sesión

```mermaid
sequenceDiagram
    actor U as Usuario
    participant V as LoginView
    participant F as LoginForm
    participant A as ModelBackend
    participant DB as MySQL
    U->>V: POST /login (usuario, contraseña)
    V->>F: is_valid()
    F->>A: authenticate(username, password)
    A->>DB: SELECT usuario WHERE nombre_usuario=?
    DB-->>A: fila (contrasena, activo, rol_id)
    A->>A: verificar hash PBKDF2 y activo
    alt credenciales válidas
        A-->>F: usuario
        V->>DB: UPDATE ultimo_acceso · INSERT sesión
        V-->>U: 302 → Panel (menú según rol)
    else inválidas o inactivo
        A-->>F: None
        V-->>U: 200 «Usuario o contraseña incorrectos…»
    end
```

## 5.2 HU-04 · Crear reserva

```mermaid
sequenceDiagram
    actor R as Recepcionista
    participant V as reserva_crear (vista)
    participant P as permisos
    participant S as reservas.services
    participant DB as MySQL
    R->>V: POST /reservas/nueva (huésped, habitación, fechas, personas)
    V->>P: tiene_permiso("reservas.gestionar")
    P-->>V: true
    V->>S: crear_reserva(...)
    S->>S: validar rango (salida > entrada, no pasado)
    S->>DB: BEGIN · SELECT habitacion … FOR UPDATE
    S->>S: validar capacidad
    S->>DB: SELECT reservas vigentes traslapadas
    alt habitación libre
        S->>DB: INSERT reserva (codigo, tarifa_noche, total_estimado, CONFIRMADA)
        S->>DB: COMMIT
        S-->>V: reserva
        V-->>R: 302 → detalle «Reserva R-… creada»
    else ocupada o capacidad excedida
        S-->>V: ValidationError
        V->>DB: ROLLBACK
        V-->>R: formulario con «ya no está disponible»
    end
```

## 5.3 HU-06 · Check-in

```mermaid
sequenceDiagram
    actor R as Recepcionista
    participant V as checkin (vista)
    participant S as reservas.services
    participant H as Habitacion
    participant DB as MySQL
    R->>V: POST /reservas/{id}/checkin
    V->>S: registrar_checkin(reserva, usuario)
    S->>DB: SELECT reserva FOR UPDATE
    S->>S: ¿CONFIRMADA?, ¿sin estancia?, ¿entrada ≤ hoy < salida?
    S->>DB: SELECT habitacion FOR UPDATE
    alt habitación DISPONIBLE
        S->>DB: INSERT estancia (checkin_real=ahora, EN_CURSO)
        S->>H: cambiar_estado(OCUPADA)
        H->>DB: UPDATE habitacion
        V-->>R: «Check-in registrado. Habitación … ocupada»
    else LIMPIEZA / MANTENIMIENTO
        S-->>V: ValidationError(motivo)
        V-->>R: «La habitación … no está lista: se encuentra en estado …»
    end
```

## 5.4 HU-07 y HU-08 · Check-out y facturación

```mermaid
sequenceDiagram
    actor R as Recepcionista
    actor C as Caja
    participant VR as checkout (vista)
    participant SR as reservas.services
    participant VF as emitir (vista)
    participant SF as facturacion.services
    participant SQ as Secuencia
    participant DB as MySQL
    R->>VR: GET /estancias/{id}/checkout
    VR->>SR: calcular_resumen(estancia)
    VR-->>R: noches, tarifa, subtotal, IVA, total
    R->>VR: POST confirmar
    VR->>SR: registrar_checkout(estancia)
    SR->>DB: UPDATE estancia FINALIZADA, reserva COMPLETADA, habitación LIMPIEZA
    VR-->>R: resumen · «La cuenta pasó a caja»
    C->>VF: GET /facturas/pendientes → elegir estancia
    C->>VF: POST /facturas/emitir/{id} (NIT, método, cargos)
    VF->>SF: emitir_factura(...)
    SF->>DB: SELECT estancia FOR UPDATE
    SF->>SF: ¿FINALIZADA? ¿sin factura vigente?
    SF->>SQ: siguiente("factura")
    SQ->>DB: SELECT secuencia FOR UPDATE · UPDATE ultimo+1
    SF->>DB: INSERT factura + detalle(s)
    SF->>SF: calcular_totales() (subtotal, 12 % IVA, total)
    SF->>DB: UPDATE totales · COMMIT
    VF-->>C: factura F-0000000N (imprimible)
```

## 5.5 HU-11 · Reportes

```mermaid
sequenceDiagram
    actor A as Administrador
    participant V as ocupacion / ingresos (vistas)
    participant S as reportes.services
    participant DB as MySQL
    A->>V: GET /reportes/ocupacion?desde&hasta
    V->>V: tiene_permiso("reportes.ver") · validar rango ≤ 1 año
    V->>S: reporte_ocupacion(desde, hasta)
    S->>DB: SELECT habitaciones activas
    S->>DB: SELECT estancias que intersectan el rango
    S->>S: contar noches ocupadas por día y por tipo
    S-->>V: % ocupación, detalle
    alt formato=csv
        V-->>A: archivo .csv
    else
        V-->>A: página (botón Imprimir)
    end
    A->>V: GET /reportes/ingresos?desde&hasta
    V->>S: reporte_ingresos(desde, hasta)
    S->>DB: SELECT facturas PAGADAS en el rango (excluye ANULADAS)
    S-->>V: total, por método, por día
    V-->>A: página / CSV
```
