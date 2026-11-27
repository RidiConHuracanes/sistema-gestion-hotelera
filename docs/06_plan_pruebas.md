# 06 · Plan y reporte de pruebas

Estructura basada en ISO/IEC/IEEE 29119-3.

## 1. Objetivo y alcance
Verificar que cada criterio de aceptación de las historias HU-01 a HU-12 se cumple, que las reglas de negocio (RN-01 a RN-09) se respetan y que cada rol solo accede a sus funciones.

**Fuera de alcance de esta versión:** pruebas de carga formales (RNF-06), pruebas de compatibilidad multinavegador automatizadas y pruebas de penetración.

## 2. Estrategia

| Nivel | Qué se prueba | Herramienta | Ubicación |
|---|---|---|---|
| Unitarias de dominio / servicios | Reglas de negocio sin HTTP: traslapes, cálculos, transiciones, correlativo | `django.test.TestCase` | `tests/test_hu*.py` (llamadas a `services`) |
| Integración (vista + BD) | Formularios, validaciones, redirecciones, mensajes, permisos 403 | Cliente de pruebas de Django | `tests/test_hu*.py` (`self.client`) |
| Humo (*smoke*) | Todas las pantallas responden 200 al rol autorizado con datos demo | `seed_demo` + cliente | `tests/test_humo_vistas.py` |
| Aceptación manual | Recorrido de cada rol en el navegador | Guion §5 | — |

**Técnicas de diseño:** partición de equivalencia (roles, estados), análisis de valores límite (rangos contiguos, noche mínima, capacidad), tablas de decisión (transiciones de estado) y pruebas basadas en criterios de aceptación.

## 3. Entorno
- Python 3.13, Django 5.2.19, SQLite en memoria (pruebas automáticas).
- Las mismas pruebas se ejecutan contra MySQL 8 con `DB_ENGINE=mysql` (requiere el permiso sobre `test_hotel_db` del script `database/mysql_setup.sql`).
- Ejecución: `python manage.py test` (≈ 25 s).

## 4. Casos de prueba automatizados

### HU-01 · Iniciar sesión
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-01 | Credenciales válidas | Sesión creada; panel del rol | `test_credenciales_validas_crean_sesion_y_muestran_panel` |
| CP-02 | Contraseña errónea / usuario inexistente | Mismo mensaje genérico en ambos casos | `test_credenciales_invalidas_mensaje_generico` |
| CP-03 | Usuario inactivo | Acceso rechazado con mensaje genérico | `test_usuario_inactivo_no_puede_ingresar` |
| CP-04 | Almacenamiento de contraseña | Hash `pbkdf2_sha256$…`, nunca texto plano | `test_contrasena_almacenada_como_hash` |
| CP-05 | Caja abre reservas/reportes; recepción abre caja/usuarios | HTTP 403 | `test_rol_no_accede_a_modulos_ajenos` |
| CP-06 | Usuario anónimo | Redirección a login con `next` | `test_anonimo_redirige_a_login` |
| CP-07 | Matriz RBAC | Todas las acciones tienen roles válidos | `test_matriz_de_permisos_consistente` |

### HU-02 · Registrar huésped
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-08 | Formulario vacío | Error en nombres, apellidos y documento; teléfono opcional | `test_campos_obligatorios` |
| CP-09 | Registro válido con espacios en el documento | Guardado y normalizado | `test_registrar_huesped` |
| CP-10 | Documento repetido (con espacios) | Rechazado | `test_no_duplicar_documento` |
| CP-11 | Búsqueda por apellido y por documento | Solo coincidencias | `test_buscar_por_nombre_o_documento` |
| CP-12 | Edición | Datos actualizados | `test_editar_huesped` |

### HU-03 · Disponibilidad
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-13 | Rangos dentro, cruzando entrada, cruzando salida, conteniendo | Habitación excluida | `test_excluye_reservas_traslapadas` |
| CP-14 | Valor límite: rango contiguo (entra el día que otro sale) | Habitación disponible | `test_rangos_contiguos_no_se_traslapan` |
| CP-15 | Reserva cancelada | No bloquea | `test_reserva_cancelada_no_bloquea` |
| CP-16 | Reserva pendiente | Sí bloquea | `test_reserva_pendiente_si_bloquea` |
| CP-17 | Filtro por personas y por tipo | Solo las que cumplen | `test_filtro_capacidad_y_tipo` |
| CP-18 | Habitación en mantenimiento | Excluida | `test_mantenimiento_excluido` |
| CP-19 | Pantalla de resultados | Muestra tipo, capacidad, tarifa y total con formato `Q 1,000.00` | `test_vista_muestra_tipo_capacidad_tarifa` |

### HU-04 · Crear reserva
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-20 | Reserva 3 noches doble | Total Q 1,500.00; código `R-AAMM-XXXXX`; Confirmada | `test_calcula_total_genera_codigo_y_confirma` |
| CP-21 | Salida = entrada | Rechazada | `test_salida_posterior_a_entrada` |
| CP-22 | Entrada en el pasado | Rechazada | `test_no_permite_fecha_pasada` |
| CP-23 | Segunda reserva traslapada | Rechazada; solo existe 1 | `test_evita_reservas_duplicadas` |
| CP-24 | Personas > capacidad | Rechazada | `test_valida_capacidad` |
| CP-25 | Flujo web completo | Redirección al detalle | `test_vista_crear_reserva` |
| CP-26 | Habitación tomada mientras se llenaba el formulario | Mensaje «ya no está disponible» | `test_vista_muestra_error_si_ya_no_esta_disponible` |

### HU-05 · Modificar / cancelar
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-27 | Mover reserva a fechas ocupadas | Rechazada | `test_modificar_revalida_disponibilidad` |
| CP-28 | Extender la propia reserva | Permitido; total recalculado | `test_modificar_su_propio_rango_no_choca_consigo_misma` |
| CP-29 | Cancelar | Estado Cancelada, usuario registrado, habitación libre | `test_cancelar_libera_y_conserva_registro` |
| CP-30 | Modificar/cancelar una cancelada | Rechazado | `test_solo_pendientes_o_confirmadas` |
| CP-31 | Cambio de tarifa del tipo | La reserva conserva Q 300.00 | `test_cambio_de_tarifa_no_altera_reserva_confirmada` |

### HU-06 · Check-in
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-32 | Check-in válido | Estancia En curso, hora real, habitación Ocupada | `test_checkin_abre_estancia_y_ocupa_habitacion` |
| CP-33 | Reserva pendiente | Rechazado | `test_solo_reservas_confirmadas` |
| CP-34 | Habitación en limpieza | Rechazado con motivo; sin estancia | `test_habitacion_no_lista_muestra_motivo` |
| CP-35 | Doble check-in | Rechazado | `test_no_doble_checkin` |
| CP-36 | Llegada anticipada | Rechazado con fecha programada | `test_no_checkin_antes_de_la_fecha` |
| CP-37 | Flujo web | Estancia creada | `test_vista_checkin` |

### HU-07 · Check-out
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-38 | Check-out mismo día | Finalizada, Limpieza, Completada; 1 noche: Q 500 + Q 60 = Q 560 | `test_checkout_finaliza_y_pasa_a_limpieza` |
| CP-39 | Estancia de 3 días | 3 noches cobradas | `test_noches_reales` |
| CP-40 | Segundo check-out | Rechazado | `test_no_checkout_de_estancia_finalizada` |
| CP-41 | Flujo web | Resumen con impuesto y total | `test_vista_muestra_resumen` |

### HU-08 · Emitir factura
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-42 | Factura con cargo adicional | 2 líneas; subtotal 350, IVA 42, total 392; Pagada | `test_factura_con_detalle_subtotal_impuesto_total` |
| CP-43 | Emitir, anular y volver a emitir | F-00000001 y F-00000002 | `test_numero_correlativo_unico` |
| CP-44 | Método inválido | Rechazado; solo 3 métodos válidos | `test_metodos_de_pago` |
| CP-45 | Segunda factura vigente | Rechazada | `test_una_sola_factura_vigente_por_estancia` |
| CP-46 | Estancia en curso | No se factura | `test_no_factura_estancia_en_curso` |
| CP-47 | Flujo web pendientes → emitir → imprimir | Factura creada, imprimible, sale de pendientes | `test_vista_emitir_e_imprimir` |

### HU-08 · Pago con tarjeta (voucher POS)
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-71 | Tarjeta con voucher válido | Se guarda el pago; monto = total; tarjeta enmascarada | `test_tarjeta_guarda_voucher_y_monto_igual_al_total` |
| CP-72 | Tarjeta sin voucher | Error; no se crea factura ni se consume número | `test_tarjeta_sin_voucher_no_emite_ni_consume_numero` |
| CP-73 | Monto del voucher distinto al total | Rechazado; se revierte la emisión | `test_monto_del_voucher_distinto_al_total_se_rechaza` |
| CP-74 | Pago en efectivo | No pide ni guarda datos de tarjeta | `test_efectivo_no_pide_ni_guarda_tarjeta` |
| CP-75 | Escribir el número completo de la tarjeta | Rechazado: solo últimos 4 dígitos (RN-10) | `test_formulario_rechaza_numero_completo` |
| CP-76 | Emitir con tarjeta desde la web sin voucher | Mensaje «Revise los datos del voucher»; sin factura | `test_vista_tarjeta_sin_voucher_muestra_error` |
| CP-77 | Ver factura y buscar por autorización | `**** **** **** 1234` y autorización visibles; búsqueda la encuentra | `test_detalle_muestra_voucher_enmascarado_y_busqueda_por_autorizacion` |
| CP-78 | Registrar pago posterior con tarjeta | Sin voucher sigue Emitida; con voucher pasa a Pagada | `test_registrar_pago_posterior_con_tarjeta` |

### HU-09 · Consultar / anular
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-48 | Búsqueda por número, huésped y fecha | Encontrada; fuera de rango no aparece | `test_buscar_por_numero_huesped_y_fecha` |
| CP-49 | Anular sin confirmar / confirmando | Sin confirmar no cambia; confirmado: Anulada con usuario y fecha | `test_anular_requiere_confirmacion_y_registra_usuario` |
| CP-50 | Eliminar factura | `ProtectedError`; sigue en BD | `test_factura_anulada_no_se_elimina` |
| CP-51 | Recepción intenta anular | 403 | `test_recepcion_no_puede_anular` |

### HU-10 · Habitaciones y tarifas
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-52 | Número repetido | Error de validación | `test_numero_unico` |
| CP-53 | Alta de habitación | Guardada con su tipo | `test_crear_habitacion_con_tipo` |
| CP-54 | Mantenimiento | Excluida de disponibilidad | `test_mantenimiento_excluye_de_disponibilidad` |
| CP-55 | Transición Ocupada → Disponible | Rechazada | `test_transicion_invalida` |
| CP-56 | Recepción crea habitación / pone mantenimiento | 403 / sin cambio | `test_recepcion_no_gestiona_inventario_ni_mantenimiento` |
| CP-57 | Recepción marca lista tras limpieza | Disponible | `test_recepcion_marca_habitacion_lista_tras_limpieza` |

### HU-11 · Reportes
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-58 | 2 hab × 2 días, 2 noches ocupadas | 50 % | `test_ocupacion_porcentaje` |
| CP-59 | Ingresos antes/después de anular | Q 672.00 → Q 0.00; 1 anulada | `test_ingresos_suma_pagadas_y_excluye_anuladas` |
| CP-60 | Recepción y caja | 403 | `test_solo_administrador` |
| CP-61 | Exportación | CSV UTF-8 con la factura; botón Imprimir | `test_exportar_csv` |

### HU-12 · Usuarios y roles
| ID | Caso | Resultado esperado | Prueba |
|---|---|---|---|
| CP-62 | Crear usuario con rol | Guardado con ese rol | `test_crear_usuario_con_un_rol` |
| CP-63 | Username repetido | Error | `test_username_unico` |
| CP-64 | Desactivar | `is_active=False`, registro conservado | `test_desactivar_sin_borrar` |
| CP-65 | Auto-desactivación del admin | Rechazada | `test_admin_no_puede_desactivarse_a_si_mismo` |
| CP-66 | Cambio de rol con sesión abierta | Nuevos permisos en la siguiente petición | `test_cambio_de_rol_aplica_de_inmediato` |
| CP-67 | Desactivar con sesión abierta | Sesión invalidada | `test_desactivar_cierra_sesiones_activas` |

### Humo
| ID | Caso | Prueba |
|---|---|---|
| CP-68 | 11 pantallas de recepción responden 200 | `test_recepcion` |
| CP-69 | 4 pantallas de caja responden 200 | `test_caja` |
| CP-70 | 12 pantallas de administración responden 200 | `test_admin` |

## 5. Guion de aceptación manual (con `seed_demo`)

| Paso | Rol | Acción | Esperado |
|---|---|---|---|
| 1 | recepcion | Panel → «Check-in» en la llegada de hoy | Mensaje de éxito; ocupadas +1 |
| 2 | recepcion | Disponibilidad para mañana, 2 personas → Reservar → elegir huésped → Guardar | Reserva confirmada con código |
| 3 | recepcion | Estancias → Check-out de la habitación 202 → Confirmar | Resumen con IVA; habitación en Limpieza |
| 4 | recepcion | Tablero → «Marcar lista» en 202 | Disponible |
| 5 | caja | Caja: por facturar → Emitir factura con cargo «Minibar» | Factura F-0000000N; Imprimir |
| 6 | admin | Facturas → abrir la anterior → Anular con motivo | Anulada con auditoría |
| 7 | admin | Reportes → Ingresos del mes → Exportar CSV | Anulada excluida del total |
| 8 | admin | Usuarios → cambiar rol de `recepcion` a Caja | En la sesión de recepción, el menú cambia al recargar |

## 6. Criterios de entrada / salida
- **Entrada:** migraciones aplicadas; `manage.py check` sin errores.
- **Salida:** 100 % de pruebas automatizadas exitosas; 0 defectos abiertos de severidad alta; guion de aceptación completado.

## 7. Resultado de la ejecución

| Fecha | Versión | Ejecutadas | Exitosas | Fallidas | Duración |
|---|---|---|---|---|---|
| 21/11/2026 | 1.0 | 70 | 70 | 0 | ≈ 22 s |
| 27/11/2026 | 1.1 (MySQL, pago con tarjeta) | 78 | 78 | 0 | ≈ 26 s |

**Defectos encontrados y corregidos durante la ejecución**

| ID | Descripción | Severidad | Corrección |
|---|---|---|---|
| DEF-01 | Montos mostrados con separador de miles regional (espacio) en lugar de coma (`Q 1 000.00`) | Baja | Filtro `moneda` con formato fijo `Q 1,000.00` |
| DEF-02 | En el menú se resaltaban dos opciones a la vez («Reservas» y «Disponibilidad») | Baja | Se marca solo la ruta con el prefijo más largo |

## 8. Riesgos de prueba y trabajo pendiente
- Prueba de carga con 50 000 reservas para validar RNF-06 (sugerido: Locust).
- Prueba de concurrencia real sobre MySQL con dos sesiones simultáneas reservando la misma habitación (SQLite serializa escrituras, por lo que no reproduce el bloqueo de filas).
