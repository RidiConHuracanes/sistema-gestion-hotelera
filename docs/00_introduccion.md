# 00 · Introducción general

## 1. Propósito del documento

Este documento reúne la documentación de ingeniería de software del **Sistema de Gestión Hotelera (SGH)** del Hotel Panamericano, desarrollado por el Grupo 2 del curso. Describe el sistema desde los requisitos hasta la operación: qué debe hacer, cómo está construido, cómo se verificó, cómo se instala y cómo se usa.

## 2. Descripción del sistema

El SGH es una aplicación web interna que digitaliza el ciclo completo de un huésped en el hotel:

1. **Registro** del huésped y **consulta de disponibilidad** de habitaciones.
2. **Reserva**, con control de traslapes, capacidad y tarifa congelada al reservar.
3. **Check-in** y **check-out**, con el estado de cada habitación actualizado en tiempo real.
4. **Facturación** con número correlativo, IVA del 12 %, cargos adicionales, cobro en efectivo, transferencia o tarjeta (con los datos del voucher del POS) y anulación auditada.
5. **Administración** de habitaciones, tarifas, usuarios y roles, más **reportes** de ocupación e ingresos.

El acceso está controlado por tres roles: **Recepcionista**, **Personal de caja** y **Administrador / Gerente**, con separación de funciones entre quien cobra y quien supervisa.

## 3. Datos del proyecto

| Elemento | Detalle |
|---|---|
| Sistema | Sistema de Gestión Hotelera (SGH) |
| Cliente | Hotel Panamericano (caso de estudio) |
| Versión documentada | 1.1 |
| Tecnologías | Python 3.13 · Django 5.2 LTS · MySQL 8/9 · Bootstrap 5.3 |
| Repositorio | GitHub (privado): `sistema-gestion-hotelera` |
| Metodología | Scrum adaptado, 4 sprints de 2 semanas |

## 4. Resumen en cifras

| Indicador | Cantidad |
|---|---|
| Historias de usuario | 12 (HU-01 a HU-12) |
| Casos de uso | 12 (CU-01 a CU-12) |
| Requisitos funcionales | 45 (RF-01 a RF-45) |
| Requisitos no funcionales | 10 (RNF-01 a RNF-10) |
| Reglas de negocio | 10 (RN-01 a RN-10) |
| Decisiones de arquitectura | 9 (ADR-01 a ADR-09) |
| Tablas del sistema en MySQL | 11, con nombres y comentarios en español |
| Pruebas automatizadas | 78 casos (CP-01 a CP-78), 100 % exitosas |

## 5. Organización del documento

| Capítulo | Contenido | Principal audiencia |
|---|---|---|
| 01 · ERS | Requisitos funcionales, no funcionales, reglas de negocio e interfaces (ISO/IEC/IEEE 29148). | Catedrático, equipo, usuarios clave |
| 02 · Casos de uso | Diagrama general y especificación de los 12 casos de uso con flujos alternos. | Analistas, equipo |
| 03 · Arquitectura | Vistas C4, capas, concurrencia, estados, despliegue, seguridad y decisiones (ADR). | Equipo técnico |
| 04 · Diseño de datos | Diagrama de clases, modelo entidad-relación y diccionario de datos de MySQL. | Equipo técnico, DBA |
| 05 · Secuencias | Diagramas de secuencia de los flujos centrales con los nombres reales del código. | Equipo técnico |
| 06 · Pruebas | Estrategia, 78 casos de prueba, guion de aceptación y resultados. | QA, catedrático |
| 07 · Trazabilidad | Relación HU → CU → RF → código → pruebas. | Catedrático, QA |
| 08 · Instalación | Instalación con SQLite o MySQL (Workbench/Docker), despliegue y respaldos. | Soporte técnico |
| 09 · Manual de usuario | Uso del sistema por rol, paso a paso, con capturas de pantalla. | Personal del hotel |
| 10 · Gestión del proyecto | Scrum, backlog, estimación, Git, estándares y riesgos. | Catedrático, equipo |
| 11 · Conclusiones | Conclusiones, recomendaciones y referencias. | Todos |
| 12 · Anexos | Estructura del repositorio, tablas de la base, usuarios demo y comandos. | Todos |

## 6. Convenciones

- Los identificadores se citan con su prefijo: **HU** historia de usuario, **CU** caso de uso, **RF** requisito funcional, **RNF** requisito no funcional, **RN** regla de negocio, **CP** caso de prueba, **ADR** decisión de arquitectura.
- Los nombres de archivos, tablas, columnas y funciones del código aparecen en `letra monoespaciada`.
- Los montos se expresan en quetzales con el formato `Q 1,250.00`.
- Las fechas de reserva son intervalos semiabiertos `[entrada, salida)`: la fecha de salida no cuenta como noche.
