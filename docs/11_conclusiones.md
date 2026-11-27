# 11 · Conclusiones, recomendaciones y referencias

## 1. Conclusiones

1. **Se cubrió el 100 % del alcance del análisis.** Las 12 historias de usuario y los 12 casos de uso definidos por el Grupo 2 están implementados, y cada uno tiene pruebas automatizadas que verifican sus criterios de aceptación (ver la matriz de trazabilidad, capítulo 07).
2. **Las reglas críticas del negocio están protegidas en el servidor, no solo en la pantalla.** La doble reserva de una habitación, la doble factura de una estancia y los huecos en la numeración se evitan con transacciones y bloqueo de filas en MySQL (`select_for_update`), lo que funciona aunque dos usuarios operen al mismo tiempo.
3. **La separación por roles aplica el principio de mínimo privilegio.** Cada rol ve solo su menú y el servidor rechaza (403) cualquier acceso fuera de su matriz de permisos. El administrador supervisa y anula, pero no cobra, lo que separa funciones incompatibles.
4. **La información con valor contable no se pierde.** Reservas, estancias y facturas no se eliminan: cambian de estado, y las anulaciones registran quién, cuándo y por qué.
5. **Los cobros con tarjeta quedan conciliables y seguros.** El sistema exige los datos del voucher del POS, verifica que el monto coincida con el total y guarda únicamente los últimos 4 dígitos de la tarjeta, conforme a PCI DSS.
6. **El diseño de datos es comprensible para el cliente.** Las 11 tablas del sistema y sus columnas están en español y llevan comentarios descriptivos visibles en MySQL Workbench; las tablas internas del framework se documentan aparte.
7. **La calidad es verificable.** Las 78 pruebas automatizadas se ejecutan en unos 26 segundos tanto en SQLite como en MySQL, y el resultado actual es 78 de 78 exitosas.

## 2. Recomendaciones

| Prioridad | Recomendación | Motivo |
|---|---|---|
| Alta | Integrar un certificador **FEL** de la SAT para emitir facturas electrónicas. | La factura actual es un comprobante interno; la ley guatemalteca exige DTE para operar. |
| Alta | Publicar el sistema solo con **HTTPS** y `DJANGO_DEBUG=False`, con respaldo diario de MySQL y prueba mensual de restauración. | Protege credenciales y datos de huéspedes y garantiza la recuperación (RNF-10). |
| Media | Agregar **bloqueo de cuenta** tras intentos fallidos y doble factor para administradores. | Reduce el riesgo de acceso indebido a datos personales. |
| Media | Ejecutar una **prueba de carga** y una prueba de concurrencia con varias sesiones reales sobre MySQL. | Confirma en condiciones reales los tiempos de RNF-06 y el bloqueo de filas. |
| Media | Registrar **consumos durante la estancia** (restaurante, minibar) desde un punto de venta. | Hoy se cargan manualmente como cargos adicionales al facturar. |
| Baja | Incorporar **gráficas e indicadores** hoteleros (ADR, RevPAR) en los reportes. | Facilita la toma de decisiones de gerencia. |
| Baja | Habilitar **reservas en línea** y sincronización con OTAs. | Amplía los canales de venta del hotel. |

## 3. Lecciones aprendidas

- Escribir las pruebas a partir de los criterios de aceptación de cada historia de usuario permitió detectar defectos antes de la entrega (ver el registro de defectos en el capítulo 06).
- Concentrar las reglas de negocio en una capa de servicios (`services.py`) hizo posible reutilizarlas desde las pantallas, los datos de demostración y las pruebas sin duplicar código.
- Mantener la documentación en el mismo repositorio que el código, en Markdown, facilitó actualizarla junto con cada cambio.

## 4. Referencias

1. ISO/IEC/IEEE. (2018). *ISO/IEC/IEEE 29148:2018 — Systems and software engineering — Life cycle processes — Requirements engineering*.
2. ISO/IEC. (2023). *ISO/IEC 25010:2023 — Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model*.
3. OWASP Foundation. (2021). *OWASP Top 10: 2021*. https://owasp.org/Top10/
4. PCI Security Standards Council. (2022). *Payment Card Industry Data Security Standard, v4.0*.
5. Django Software Foundation. (2025). *Django 5.2 documentation*. https://docs.djangoproject.com/en/5.2/
6. Oracle Corporation. *MySQL Reference Manual*. https://dev.mysql.com/doc/
7. Brown, S. *The C4 model for visualising software architecture*. https://c4model.com/
8. Schwaber, K. y Sutherland, J. (2020). *La Guía de Scrum*. https://scrumguides.org/
9. Sommerville, I. (2016). *Software Engineering* (10.ª ed.). Pearson.
10. Grupo 2. (2026). *Tarea Grupo 2 — Sistema de Gestión Hotelera* (documento de análisis). Universidad Panamericana de Guatemala.
