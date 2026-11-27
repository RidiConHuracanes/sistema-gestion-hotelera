# Generar el documento formal (Word y PDF)

Scripts para reconstruir `entrega/SGH_Documentacion_Ingenieria_Software.docx` y `.pdf` desde `docs/*.md`.

Requisitos: Python con Pillow, Node.js 18+, Microsoft Edge y Microsoft Word (Windows).

```powershell
cd docs\herramientas
npm install                                   # docx y marked
python render_mermaid.py ..\ ..\diagramas     # diagramas Mermaid -> PNG (requiere internet: mermaid por CDN)
node build.js ..\ ..\diagramas\manifest.json borrador.docx
powershell -File word_export.ps1 "$PWD\borrador.docx" "$PWD\..\..\entrega\SGH_Documentacion_Ingenieria_Software.docx" "$PWD\..\..\entrega\SGH_Documentacion_Ingenieria_Software.pdf"
```

`word_export.ps1` abre el borrador en Word para calcular el índice, el índice de figuras y la numeración de páginas, y exporta el PDF.

Capturas de pantalla del manual (opcional, con una base SQLite de demostración aparte):

```powershell
$env:DB_ENGINE="sqlite"; $env:SQLITE_NAME="$env:TEMP\demo_capturas.sqlite3"
..\..\.venv\Scripts\python ..\..\manage.py migrate; ..\..\.venv\Scripts\python ..\..\manage.py seed_demo
..\..\.venv\Scripts\python capturar_html.py ..\.. $env:TEMP\capturas
python fotografiar.py $env:TEMP\capturas ..\img
```
