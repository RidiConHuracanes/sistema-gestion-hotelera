# 10 · Gestión del proyecto

## 1. Metodología
Marco **Scrum** adaptado a un equipo académico de 4 integrantes, con iteraciones (sprints) de 2 semanas.

| Rol Scrum | Responsabilidad |
|---|---|
| Product Owner | Prioriza el backlog según el valor para el hotel (representa a gerencia). |
| Scrum Master | Facilita ceremonias, elimina impedimentos, vela por la Definición de Hecho. |
| Equipo de desarrollo | Analiza, diseña, implementa y prueba los incrementos. |

> Asignen los nombres de los integrantes a cada rol según su organización interna.

**Ceremonias:** planificación de sprint, reunión diaria breve (asíncrona por chat cuando no hay clase), revisión con demo al final del sprint y retrospectiva.

## 2. Product backlog y estimación

Estimación en puntos de historia (Fibonacci), según complejidad y riesgo.

| HU | Historia | Prioridad | Puntos | Sprint |
|---|---|---|---|---|
| HU-01 | Iniciar sesión | Alta | 3 | 1 |
| HU-12 | Gestionar usuarios y roles | Media | 3 | 1 |
| HU-10 | Habitaciones y tarifas | Alta | 5 | 1 |
| HU-02 | Registrar huésped | Alta | 3 | 2 |
| HU-03 | Consultar disponibilidad | Alta | 5 | 2 |
| HU-04 | Crear reserva | Alta | 8 | 2 |
| HU-05 | Modificar / cancelar reserva | Media | 5 | 3 |
| HU-06 | Check-in | Alta | 3 | 3 |
| HU-07 | Check-out | Alta | 5 | 3 |
| HU-08 | Emitir factura | Alta | 8 | 4 |
| HU-09 | Consultar / anular factura | Media | 5 | 4 |
| HU-11 | Reportes | Alta | 8 | 4 |
| | **Total** | | **61** | 4 sprints |

**Orden de los sprints:** primero la base (seguridad e inventario), luego el flujo de reservas, después la estancia y al final la facturación y reportes, que dependen de datos de los sprints anteriores.

## 3. Definición de Hecho (DoD)
Una historia está terminada cuando:
1. Cumple todos sus criterios de aceptación.
2. Tiene pruebas automatizadas que cubren cada criterio y la suite completa pasa.
3. Respeta la matriz de permisos (prueba de acceso 403 para roles no autorizados).
4. El código fue revisado por otro integrante (pull request).
5. `manage.py check` y `makemigrations --check` sin pendientes.
6. La documentación afectada (ERS, trazabilidad, manual) está actualizada.

## 4. Gestión de la configuración (Git)
- Rama `main` siempre desplegable; trabajo en ramas `feature/HU-XX-descripcion` y `fix/...`.
- Integración por **pull request** con al menos una revisión.
- Mensajes de commit en imperativo y con referencia a la historia: `HU-04: valida disponibilidad al confirmar reserva`.
- Versionado semántico de entregas (`v1.0.0`).
- Nunca se suben `.env`, `db.sqlite3` ni `.venv` (ver `.gitignore`).

## 5. Estándares de código
- PEP 8, longitud de línea 120; nombres de dominio en español (coherentes con el análisis), términos técnicos en inglés solo cuando son del framework.
- Reglas de negocio únicamente en `services.py` o en métodos de modelo; las vistas orquestan.
- Toda operación que modifica datos: `@require_POST` + permiso + transacción.
- Docstrings en módulos y funciones de servicio con referencia a la HU/CU que implementan.

## 6. Gestión de riesgos

| ID | Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|---|
| R1 | Doble reserva por concurrencia | Media | Alto | Bloqueo pesimista + revalidación al confirmar (ADR-04) |
| R2 | Pérdida de datos | Baja | Alto | Respaldo diario y prueba de restauración mensual |
| R3 | Requisitos fiscales (FEL) no cubiertos | Alta | Medio | Comprobante interno en v1; integración con certificador FEL en v2 |
| R4 | Rotación o disponibilidad del equipo | Media | Medio | Código documentado, pruebas como especificación ejecutable, revisiones cruzadas |
| R5 | Acceso indebido a información de huéspedes | Baja | Alto | RBAC, contraseñas robustas, HTTPS, sesiones con expiración |
| R6 | Diferencias SQLite vs MySQL | Media | Bajo | Ejecutar la suite en MySQL antes de cada entrega (`docker compose`) |

## 7. Hoja de ruta (v2)
- Integración con certificador FEL de la SAT para facturas electrónicas.
- Bloqueo de cuenta por intentos fallidos y doble factor para administradores.
- Reservas en línea para huéspedes y sincronización con OTAs.
- Cargos de consumo durante la estancia (restaurante, minibar) desde un punto de venta.
- Gráficas en reportes y tablero de indicadores (ADR, RevPAR).
