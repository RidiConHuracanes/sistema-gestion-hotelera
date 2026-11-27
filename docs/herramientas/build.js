// Genera el documento formal (.docx) a partir de docs/*.md
// Uso: node build.js <docsDir> <manifest.json> <salida.docx>
const fs = require("fs");
const path = require("path");
const { marked } = require("marked");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, BorderStyle, ShadingType, ImageRun, TableOfContents, Header, Footer, PageNumber,
  LevelFormat, PageBreak, SequentialIdentifier, TabStopType, VerticalAlign, TableLayoutType, PageOrientation,
} = require("docx");

const [docsDir, manifestPath, salida] = process.argv.slice(2);
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const diag = {};
for (const d of manifest) diag[`${d.md}#${d.index}`] = d;

// Paleta formal (coherente con la interfaz amarilla del SGH)
const C = { titulo: "5C4300", acento: "C99400", cabecera: "FFE28A", cebra: "FFFBEA", texto: "222222", gris: "666666", borde: "D9C9A3" };
const FUENTE = "Calibri";
const ANCHO = 9360; // 6.5" útiles en carta con márgenes de 1"

const fecha = "27 de noviembre de 2026";
const version = "1.1";

// ---------- utilidades ----------
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function limpiar(t) {
  return t.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
}

// Inline tokens -> TextRun[]
function inline(tokens, base = {}) {
  const out = [];
  for (const t of tokens || []) {
    switch (t.type) {
      case "strong": out.push(...inline(t.tokens, { ...base, bold: true })); break;
      case "em": out.push(...inline(t.tokens, { ...base, italics: true })); break;
      case "del": out.push(...inline(t.tokens, { ...base, strike: true })); break;
      case "codespan":
        out.push(new TextRun({ ...base, text: limpiar(t.text), font: "Consolas", size: (base.size || 22) - 2, color: "6B4F00" }));
        break;
      case "link": out.push(...inline(t.tokens, base)); break;
      case "br": out.push(new TextRun({ ...base, break: 1 })); break;
      case "escape": case "text":
        if (t.tokens) out.push(...inline(t.tokens, base));
        else out.push(new TextRun({ ...base, text: limpiar(t.text) }));
        break;
      case "image": break; // las imágenes se tratan como bloque
      case "html": break;
      default: if (t.text) out.push(new TextRun({ ...base, text: limpiar(t.text) }));
    }
  }
  return out;
}
function textoPlano(tokens) {
  return (tokens || []).map(t => t.tokens ? textoPlano(t.tokens) : limpiar(t.text || "")).join("");
}

// ---------- figuras ----------
function figura(file, maxW = 624, maxH = 800) {
  const { w, h } = pngSize(file);
  let ww = maxW, hh = Math.round(h * maxW / w);
  if (hh > maxH) { hh = maxH; ww = Math.round(w * maxH / h); }
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
    children: [new ImageRun({ type: "png", data: fs.readFileSync(file), transformation: { width: ww, height: hh },
      altText: { title: "Figura", description: path.basename(file), name: path.basename(file) } })],
  });
}
function leyenda(texto) {
  return new Paragraph({
    style: "Caption", alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun("Figura "), new TextRun({ children: [new SequentialIdentifier("Figura")] }), new TextRun(`. ${texto}`)],
  });
}

// ---------- tablas ----------
function tabla(t) {
  const filas = [t.header, ...t.rows];
  const n = t.header.length;
  const largo = Array(n).fill(4);
  for (const f of filas) f.forEach((c, i) => { largo[i] = Math.max(largo[i], Math.min(60, textoPlano(c.tokens).length)); });
  // Ancho mínimo: la palabra más larga de la columna no debe partirse (~100 DXA por carácter a 9 pt).
  const palabra = Array(n).fill(3);
  for (const f of filas) f.forEach((c, i) => {
    for (const w of textoPlano(c.tokens).split(/\s+/)) palabra[i] = Math.max(palabra[i], Math.min(w.length, 22));
  });
  const minimo = palabra.map(p => p * 100 + 200);
  const suma = largo.reduce((a, b) => a + b, 0);
  let anchos = largo.map((l, i) => Math.max(minimo[i], Math.round(ANCHO * l / suma)));
  // Si los mínimos exceden el ancho, se reduce proporcionalmente lo que sobra en las columnas amplias.
  let exceso = anchos.reduce((a, b) => a + b, 0) - ANCHO;
  while (exceso > 0) {
    const holgura = anchos.map((a, i) => Math.max(0, a - minimo[i]));
    const totalH = holgura.reduce((a, b) => a + b, 0);
    if (!totalH) break;
    anchos = anchos.map((a, i) => a - Math.round(exceso * holgura[i] / totalH));
    exceso = anchos.reduce((a, b) => a + b, 0) - ANCHO;
    if (Math.abs(exceso) < 5) break;
  }
  const ajuste = ANCHO - anchos.reduce((a, b) => a + b, 0);
  anchos[anchos.indexOf(Math.max(...anchos))] += ajuste;
  const borde = { style: BorderStyle.SINGLE, size: 4, color: C.borde };
  const bordes = { top: borde, bottom: borde, left: borde, right: borde };
  const celda = (c, i, esCab, r) => new TableCell({
    width: { size: anchos[i], type: WidthType.DXA }, borders: bordes, verticalAlign: VerticalAlign.CENTER,
    shading: esCab ? { type: ShadingType.CLEAR, fill: C.cabecera, color: "auto" }
      : (r % 2 ? { type: ShadingType.CLEAR, fill: C.cebra, color: "auto" } : undefined),
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({
      alignment: t.align[i] === "right" ? AlignmentType.RIGHT : t.align[i] === "center" ? AlignmentType.CENTER : AlignmentType.LEFT,
      spacing: { before: 0, after: 0, line: 252 },
      children: inline(c.tokens, { size: 18, bold: esCab || undefined, color: esCab ? C.titulo : C.texto }),
    })],
  });
  return new Table({
    width: { size: ANCHO, type: WidthType.DXA }, columnWidths: anchos, layout: TableLayoutType.FIXED,
    rows: filas.map((f, r) => new TableRow({ tableHeader: r === 0, cantSplit: true, children: f.map((c, i) => celda(c, i, r === 0, r)) })),
  });
}

// ---------- listas ----------
let instanciaNum = 0;
function lista(tok, nivel, salida, instancia) {
  if (tok.ordered && instancia === undefined) instancia = ++instanciaNum;
  for (const item of tok.items) {
    const runs = [];
    const sub = [];
    for (const t of item.tokens) {
      if (t.type === "list") sub.push(t);
      else if (t.type === "text" || t.type === "paragraph") runs.push(...inline(t.tokens || [t]));
    }
    salida.push(new Paragraph({
      numbering: tok.ordered ? { reference: "num", level: nivel, instance: instancia } : { reference: "vinetas", level: nivel },
      spacing: { after: 60 }, children: runs,
    }));
    for (const s of sub) lista(s, nivel + 1, salida, s.ordered ? ++instanciaNum : undefined);
  }
}

// ---------- documento por capítulo ----------
function capitulo(mdFile, cuerpo) {
  const md = fs.readFileSync(path.join(docsDir, mdFile), "utf8");
  const tokens = marked.lexer(md);
  let ultimoTitulo = "";
  let iMermaid = 0;
  for (const t of tokens) {
    switch (t.type) {
      case "heading": {
        const nivel = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4][Math.min(t.depth, 4) - 1];
        ultimoTitulo = textoPlano(t.tokens);
        cuerpo.push(new Paragraph({ heading: nivel, pageBreakBefore: t.depth === 1, children: inline(t.tokens) }));
        break;
      }
      case "paragraph": {
        const imgs = t.tokens.filter(x => x.type === "image");
        if (imgs.length) {
          for (const im of imgs) {
            const f = path.join(docsDir, im.href);
            cuerpo.push(figura(f, 600, 760), leyenda(im.text));
          }
          break;
        }
        cuerpo.push(new Paragraph({ spacing: { after: 120 }, children: inline(t.tokens) }));
        break;
      }
      case "code": {
        if (t.lang === "mermaid") {
          const d = diag[`${mdFile}#${iMermaid++}`];
          const texto = ultimoTitulo.replace(/^[\d.]+\s*/, "");
          if (d && d.w > 2400) {
            // Diagramas anchos: página horizontal propia para que se lean impresos.
            cuerpo.push({ apaisado: [figura(d.png, 864, 520), leyenda(texto)] });
          } else if (d) {
            cuerpo.push(figura(d.png, 624, d.h > d.w * 1.6 ? 860 : 760), leyenda(texto));
          }
          break;
        }
        const lineas = t.text.split("\n");
        lineas.forEach((l, i) => cuerpo.push(new Paragraph({
          shading: { type: ShadingType.CLEAR, fill: "F6F3EA", color: "auto" },
          spacing: { before: i === 0 ? 80 : 0, after: i === lineas.length - 1 ? 140 : 0, line: 240 },
          indent: { left: 200, right: 200 }, keepLines: true,
          children: [new TextRun({ text: l || " ", font: "Consolas", size: 17, color: "333333" })],
        })));
        break;
      }
      case "table": cuerpo.push(tabla(t), new Paragraph({ spacing: { after: 120 }, children: [] })); break;
      case "list": lista(t, 0, cuerpo); break;
      case "blockquote": {
        for (const p of t.tokens) {
          cuerpo.push(new Paragraph({
            indent: { left: 360 }, spacing: { before: 60, after: 120 },
            border: { left: { style: BorderStyle.SINGLE, size: 18, color: C.acento, space: 10 } },
            shading: { type: ShadingType.CLEAR, fill: "FFF8E1", color: "auto" },
            children: inline(p.tokens || [], { italics: true, color: "4A3B00" }),
          }));
        }
        break;
      }
      default: break; // hr, space, html
    }
  }
}

// ---------- portada ----------
function portada() {
  const p = (text, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 120, before: o.before ?? 0 },
    children: [new TextRun({ text, font: FUENTE, size: o.size || 24, bold: o.bold, color: o.color || C.texto, allCaps: o.caps })] });
  const linea = new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 200 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: C.acento, space: 1 } }, children: [] });
  const integrantes = [
    ["René Alejandro Osorio Natareno", "000130276"],
    ["Juan David Olayo García", "000126902"],
    ["José Alejandro López Cobo", "000110691"],
    ["Josúe David López Recinos", "—"],
  ];
  const borde = { style: BorderStyle.SINGLE, size: 4, color: C.borde };
  const b = { top: borde, bottom: borde, left: borde, right: borde };
  const cel = (t, w, cab) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: b,
    shading: cab ? { type: ShadingType.CLEAR, fill: C.cabecera, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 120, right: 120 },
    children: [new Paragraph({ alignment: AlignmentType.LEFT, children: [new TextRun({ text: t, size: 22, bold: cab, color: cab ? C.titulo : C.texto })] })] });
  const tablaInt = new Table({ width: { size: 6400, type: WidthType.DXA }, columnWidths: [4600, 1800], alignment: AlignmentType.CENTER,
    rows: [new TableRow({ children: [cel("Integrante", 4600, true), cel("Carné", 1800, true)] }),
      ...integrantes.map(([n, c]) => new TableRow({ children: [cel(n, 4600), cel(c, 1800)] }))] });
  return [
    p("Universidad Panamericana de Guatemala", { size: 32, bold: true, color: C.titulo, before: 600 }),
    p("Facultad de Ingeniería en Sistemas y Ciencias Aplicadas", { size: 24 }),
    p("Curso: Ingeniería en Software", { size: 24, after: 60 }),
    linea,
    p("Sistema de Gestión Hotelera (SGH)", { size: 48, bold: true, color: C.titulo, before: 600, after: 120 }),
    p("Documentación de Ingeniería de Software", { size: 30, color: C.acento, after: 80 }),
    p("Requisitos · Casos de uso · Arquitectura · Datos · Pruebas · Manuales", { size: 22, color: C.gris, after: 900 }),
    p("Catedrático: Mateo Juan Gaspar", { size: 24, after: 300 }),
    p("Grupo 2", { size: 26, bold: true, color: C.titulo, after: 160 }),
    tablaInt,
    p(`Versión ${version}`, { size: 22, color: C.gris, before: 900, after: 60 }),
    p(`Guatemala, ${fecha}`, { size: 22, color: C.gris }),
  ];
}

function controlVersiones() {
  const filas = [
    ["Versión", "Fecha", "Descripción", "Autor"],
    ["0.1", "28/08/2026", "Análisis inicial: actores, historias de usuario, casos de uso, diagramas de clases, ER y secuencia.", "Grupo 2"],
    ["1.0", "21/11/2026", "Implementación completa, requisitos refinados, arquitectura, plan de pruebas (70 casos) y manuales.", "Grupo 2"],
    ["1.1", "27/11/2026", "Base de datos MySQL con nombres y comentarios en español, pago con tarjeta (voucher POS), 78 pruebas, capturas de pantalla, conclusiones y anexos.", "Grupo 2"],
  ];
  const t = { header: filas[0].map(x => ({ tokens: [{ type: "text", text: x }] })),
    rows: filas.slice(1).map(f => f.map(x => ({ tokens: [{ type: "text", text: x }] }))), align: [null, null, null, null] };
  return [
    new Paragraph({ style: "TituloSinNumero", children: [new TextRun("Control de versiones del documento")] }),
    tabla(t),
    new Paragraph({ spacing: { before: 240 }, children: [new TextRun({ text: "Aprobación", bold: true, color: C.titulo })] }),
    new Paragraph({ spacing: { after: 120 }, children: [new TextRun("Documento elaborado por el Grupo 2 y presentado al catedrático del curso para su evaluación.")] }),
  ];
}

// ---------- ensamblado ----------
const capitulos = fs.readdirSync(docsDir).filter(f => /^\d\d_.*\.md$/.test(f)).sort();
const cuerpo = [];
for (const c of capitulos) capitulo(c, cuerpo);

const cabecera = new Header({ children: [new Paragraph({
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: C.acento, space: 4 } },
  tabStops: [{ type: TabStopType.RIGHT, position: ANCHO }],
  children: [new TextRun({ text: "Sistema de Gestión Hotelera (SGH)", size: 16, color: C.gris }),
    new TextRun({ text: `\tDocumentación de Ingeniería de Software · v${version}`, size: 16, color: C.gris })],
})] });
const pie = new Footer({ children: [new Paragraph({
  tabStops: [{ type: TabStopType.RIGHT, position: ANCHO }],
  children: [new TextRun({ text: "Grupo 2 · Universidad Panamericana de Guatemala", size: 16, color: C.gris }),
    new TextRun({ children: ["\tPágina ", PageNumber.CURRENT], size: 16, color: C.gris })],
})] });

// Cabecera y pie para páginas horizontales (9" útiles)
const ANCHO_H = 12960;
const cabeceraH = new Header({ children: [new Paragraph({
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: C.acento, space: 4 } },
  tabStops: [{ type: TabStopType.RIGHT, position: ANCHO_H }],
  children: [new TextRun({ text: "Sistema de Gestión Hotelera (SGH)", size: 16, color: C.gris }),
    new TextRun({ text: `\tDocumentación de Ingeniería de Software · v${version}`, size: 16, color: C.gris })],
})] });
const pieH = new Footer({ children: [new Paragraph({
  tabStops: [{ type: TabStopType.RIGHT, position: ANCHO_H }],
  children: [new TextRun({ text: "Grupo 2 · Universidad Panamericana de Guatemala", size: 16, color: C.gris }),
    new TextRun({ children: ["\tPágina ", PageNumber.CURRENT], size: 16, color: C.gris })],
})] });

const doc = new Document({
  creator: "Grupo 2", title: "Sistema de Gestión Hotelera (SGH) — Documentación de Ingeniería de Software",
  description: "Documentación formal de ingeniería de software del SGH", language: "es-GT",
  styles: {
    default: { document: { run: { font: FUENTE, size: 22, color: C.texto }, paragraph: { spacing: { line: 276 } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 36, bold: true, color: C.titulo },
        paragraph: { spacing: { before: 0, after: 240 }, keepNext: true, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: C.acento, space: 6 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 28, bold: true, color: C.titulo },
        paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 24, bold: true, color: "6B4F00" },
        paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 2 } },
      { id: "Heading4", name: "Heading 4", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 22, bold: true, italics: true, color: "6B4F00" },
        paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 3 } },
      { id: "Caption", name: "Caption", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 18, italics: true, color: C.gris }, paragraph: { spacing: { before: 0, after: 240 } } },
      { id: "TituloSinNumero", name: "Titulo sin numero", basedOn: "Normal", next: "Normal",
        run: { font: FUENTE, size: 32, bold: true, color: C.titulo },
        paragraph: { spacing: { before: 0, after: 240 }, keepNext: true,
          border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: C.acento, space: 6 } } } },
    ],
  },
  numbering: { config: [
    { reference: "vinetas", levels: [0, 1, 2].map(l => ({ level: l, format: LevelFormat.BULLET, text: ["•", "◦", "▪"][l],
      alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360 * (l + 1), hanging: 260 } } } })) },
    { reference: "num", levels: [0, 1, 2].map(l => ({ level: l, format: [LevelFormat.DECIMAL, LevelFormat.LOWER_LETTER, LevelFormat.LOWER_ROMAN][l],
      text: `%${l + 1}.`, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360 * (l + 1), hanging: 300 } } } })) },
  ] },
  sections: secciones(),
});

function secciones() {
  const margen = { top: 1440, bottom: 1300, left: 1440, right: 1440, header: 600, footer: 600 };
  const vertical = (children, primera) => ({
    properties: { page: { size: { width: 12240, height: 15840 }, margin: margen, ...(primera ? { pageNumbers: { start: 1 } } : {}) } },
    headers: { default: cabecera }, footers: { default: pie }, children,
  });
  const horizontal = (children) => ({
    properties: { page: { size: { width: 12240, height: 15840, orientation: PageOrientation.LANDSCAPE }, margin: margen } },
    headers: { default: cabeceraH }, footers: { default: pieH }, children,
  });
  const out = [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    children: portada() }];
  let actual = [
    ...controlVersiones(),
    new Paragraph({ children: [new PageBreak()] }),
    new Paragraph({ style: "TituloSinNumero", children: [new TextRun("Contenido")] }),
    new TableOfContents("Contenido", { hyperlink: true, headingStyleRange: "1-2" }),
    new Paragraph({ children: [new PageBreak()] }),
    new Paragraph({ style: "TituloSinNumero", children: [new TextRun("Índice de figuras")] }),
    new TableOfContents("Índice de figuras", { hyperlink: true, captionLabelIncludingNumbers: "Figura" }),
  ];
  let primera = true;
  for (const b of cuerpo) {
    if (b.apaisado) {
      out.push(vertical(actual, primera)); primera = false; actual = [];
      out.push(horizontal(b.apaisado));
    } else actual.push(b);
  }
  if (actual.length) out.push(vertical(actual, primera));
  return out;
}

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(salida, buf); console.log("ok", salida, buf.length, "bytes,", cuerpo.length, "bloques"); });
