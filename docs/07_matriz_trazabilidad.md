# 07 · Matriz de trazabilidad

Permite seguir cada historia desde el requisito hasta el código y la prueba que la verifica (trazabilidad bidireccional).

| HU | Prioridad | CU | Requisitos | Reglas | Implementación principal | Casos de prueba | Estado |
|---|---|---|---|---|---|---|---|
| HU-01 Iniciar sesión | Alta | CU-01 | RF-01 – RF-05 | — | `cuentas/views.py::LoginView`, `cuentas/forms.py::LoginForm`, `cuentas/permisos.py` | CP-01 – CP-07 | ✅ |
| HU-02 Registrar huésped | Alta | CU-02 | RF-10 – RF-13 | — | `huespedes/models.py`, `huespedes/forms.py`, `huespedes/views.py` | CP-08 – CP-12 | ✅ |
| HU-03 Consultar disponibilidad | Alta | CU-03 | RF-14 – RF-16 | RN-01 | `habitaciones/models.py::HabitacionQuerySet.disponibles`, `reservas/views.py::disponibilidad` | CP-13 – CP-19 | ✅ |
| HU-04 Crear reserva | Alta | CU-04 | RF-17 – RF-20 | RN-01 – RN-04 | `reservas/services.py::crear_reserva`, `reservas/views.py::reserva_crear` | CP-20 – CP-26 | ✅ |
| HU-05 Modificar / cancelar | Media | CU-05 | RF-21, RF-22 | RN-04, RN-08 | `reservas/services.py::modificar_reserva, cancelar_reserva, confirmar_reserva` | CP-27 – CP-31 | ✅ |
| HU-06 Check-in | Alta | CU-06 | RF-23 – RF-25 | RN-07 | `reservas/services.py::registrar_checkin` | CP-32 – CP-37 | ✅ |
| HU-07 Check-out | Alta | CU-07 | RF-26 – RF-29 | RN-05 – RN-07 | `reservas/services.py::registrar_checkout, calcular_resumen`, `habitaciones/views.py::cambiar_estado` | CP-38 – CP-41, CP-57 | ✅ |
| HU-08 Emitir factura | Alta | CU-08 | RF-30 – RF-35, RF-45 | RN-06, RN-10 | `facturacion/services.py::emitir_factura`, `facturacion/models.py::Secuencia`, `facturacion/models.py::PagoTarjeta` | CP-42 – CP-47, CP-71 – CP-78 | ✅ |
| HU-09 Consultar / anular factura | Media | CU-09 | RF-36, RF-37 | RN-08, RN-09 | `facturacion/views.py::lista`, `facturacion/services.py::anular_factura` | CP-48 – CP-51 | ✅ |
| HU-10 Habitaciones y tarifas | Alta | CU-10 | RF-38 – RF-40 | RN-04, RN-07 | `habitaciones/models.py`, `habitaciones/views.py`, `reservas/models.py::Reserva.tarifa_noche` | CP-31, CP-52 – CP-57 | ✅ |
| HU-11 Reportes | Alta | CU-11 | RF-41 – RF-44 | RN-09 | `reportes/services.py`, `reportes/views.py` | CP-58 – CP-61 | ✅ |
| HU-12 Usuarios y roles | Media | CU-12 | RF-06 – RF-09 | — | `cuentas/models.py::Usuario`, `cuentas/views.py::Usuario*View` | CP-62 – CP-67 | ✅ |

## Requisitos no funcionales

| RNF | Implementación / evidencia | Verificación |
|---|---|---|
| RNF-01 Contraseñas | Hasher PBKDF2 de Django, `AUTH_PASSWORD_VALIDATORS` | CP-04 |
| RNF-02 CSRF / inyección | `CsrfViewMiddleware`, `@require_POST`, ORM | Revisión de código |
| RNF-03 Sesión | `SESSION_COOKIE_AGE`, `SESSION_EXPIRE_AT_BROWSER_CLOSE` | Configuración |
| RNF-04 No repudio | Campos `usuario`, `cancelada_por`, `usuario_checkin/checkout`, `anulada_por`; logger `sgh.*` | CP-29, CP-49 |
| RNF-05 Integridad transaccional | `ATOMIC_REQUESTS`, `@transaction.atomic`, `select_for_update` | CP-23, CP-43, CP-45 |
| RNF-06 Rendimiento | Índices `idx_reserva_rango`, `idx_factura_fecha_estado`; `select_related` | Pendiente (prueba de carga) |
| RNF-07 Usabilidad | Plantillas Bootstrap, menú por rol, mensajes de negocio | Guion de aceptación |
| RNF-08 Mantenibilidad | Apps por subdominio, `services.py`, 78 pruebas | CP-01 – CP-78 |
| RNF-09 Portabilidad | `.env`, `DB_ENGINE` | Manual de instalación |
| RNF-10 Respaldo | Procedimiento `mysqldump` | Manual de instalación |
