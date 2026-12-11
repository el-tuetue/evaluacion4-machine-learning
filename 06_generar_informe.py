"""Paso 6: genera el informe Word a partir de las mediciones guardadas en resultados/."""
import json
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from comun import RESULTADOS

R = lambda n: json.load(open(os.path.join(RESULTADOS, n), encoding="utf-8"))
V, S, E, M = R("variantes.json"), R("servicio.json"), R("entrenamiento_base.json"), R("memoria.json")
CI = R("ci.json") if os.path.exists(os.path.join(RESULTADOS, "ci.json")) else None
var = {r["variante"]: r for r in V["variantes"]}
ELEGIDA = "ONNX + cuantización dinámica int8"
e = var[ELEGIDA]
TB = V["tam_base_tflite_kb"]
f1 = lambda x: f"{x:.1f}".replace(".", ",")
f2 = lambda x: f"{x:.2f}".replace(".", ",")
f3 = lambda x: f"{x:.3f}".replace(".", ",")
pct = lambda x: f"{x * 100:.2f} %".replace(".", ",")

import copy
import re
import sys

PLANTILLA = os.path.join(os.path.dirname(RESULTADOS), "plantilla", "Plantilla INACAP.docx")
TITULO = "Evaluación Sumativa 4 – Modelo Deep Learning en producción"
doc = Document(PLANTILLA)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def texto_p(p_el):
    return "".join(t.text or "" for t in p_el.iter(W + "t"))


def poner_texto(p_el, texto):
    """Deja el texto en el primer w:t del párrafo y vacía los demás (conserva el formato)."""
    ts = list(p_el.iter(W + "t"))
    ts[0].text = texto
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.text = ""


# Portada: los cuadros de texto aparecen dos veces (versión moderna y de compatibilidad)
PORTADA = {
    "Guía Informe de Proyecto": "Informe Evaluación Sumativa 4",
    "Unidad 1:": "Unidad 4: Implementación modelo Deep Learning",
    "Asignatura:": "Asignatura: Machine Learning (TIEL26)",
    "Sección:": "Sección: ",
    "Nombre del docente:": "Nombre del docente: ",
    "Nombre de los integrantes del grupo:": "Nombre de los integrantes del grupo: Roberto Mardones, Matías Gómez",
    "Fecha de entrega": "Fecha de entrega: 10 de diciembre de 2026",
}
for caja in doc.element.body.iter(W + "txbxContent"):
    for p_el in caja.iter(W + "p"):
        tx = texto_p(p_el).strip()
        for clave, valor in PORTADA.items():
            if tx.startswith(clave) and list(p_el.iter(W + "t")):
                poner_texto(p_el, valor)
                break

# Índice: se conserva el campo TOC (Word lo actualiza); se borra la instrucción y todo lo de ejemplo
hijos = list(doc.element.body)
for i, el in enumerate(hijos):
    if el.tag == W + "p" and texto_p(el).strip().startswith("Una vez finalizado el informe, actualiza"):
        corte = i
        break
for el in hijos[corte:]:
    if el.tag != W + "sectPr":
        doc.element.body.remove(el)
# Párrafos vacíos que quedaban entre el índice y la instrucción
while (ult := doc.element.body[-2]).tag == W + "p" and not texto_p(ult).strip() and "fldChar" not in ult.xml:
    doc.element.body.remove(ult)

# Pie de página
for sec in doc.sections:
    for pie in (sec.footer, sec.even_page_footer, sec.first_page_footer):
        for par in pie.paragraphs:
            if "Nombre del informe" in par.text:
                poner_texto(par._p, TITULO)


def sin_numeracion(par):
    pPr = par._p.get_or_add_pPr()
    numPr = OxmlElement("w:numPr")
    for tag, val in (("w:ilvl", "0"), ("w:numId", "0")):
        el = OxmlElement(tag); el.set(qn("w:val"), val); numPr.append(el)
    pPr.insert(0, numPr) if pPr.find(qn("w:pStyle")) is None else pPr.find(qn("w:pStyle")).addnext(numPr)


def nivel_esquema(par, nivel):
    pPr = par._p.get_or_add_pPr()
    el = OxmlElement("w:outlineLvl"); el.set(qn("w:val"), str(nivel))
    pPr.append(el)


# El campo TOC de la plantilla separa estilos con comas, que Word en español no reconoce:
# se usa el nivel de esquema de cada título (\u), que funciona en cualquier idioma.
for instr in doc.element.body.iter(W + "instrText"):
    if "TOC" in (instr.text or ""):
        instr.text = ' TOC \\o "1-2" \\h \\z \\u '


def h(texto, n=1):
    """Nivel 1: Título1 (numeración romana de la plantilla). Nivel 2: Estilo5 sin numeración automática."""
    texto = re.sub(r"^(\d+(\.\d+)?\.?)\s+", "", texto)
    if n == 1:
        par = doc.add_paragraph(texto, style="Título1")
        nivel_esquema(par, 0)
        if texto == "Introducción":  # el índice queda solo en su página
            par.paragraph_format.page_break_before = True
    else:
        par = doc.add_paragraph(texto, style="Estilo5")
        sin_numeracion(par)
        nivel_esquema(par, 1)
        par.paragraph_format.space_before = Pt(10)
        par.paragraph_format.space_after = Pt(4)


def p(texto="", negrita=None):
    par = doc.add_paragraph(style="Estilo4")
    par.paragraph_format.space_after = Pt(6)
    if negrita:
        par.add_run(negrita).bold = True
    par.add_run(texto)
    return par


def viñetas(items):
    for it in items:
        par = doc.add_paragraph(style="List Paragraph")
        pPr = par._p.get_or_add_pPr()
        numPr = OxmlElement("w:numPr")
        for tag, val in (("w:ilvl", "0"), ("w:numId", "1")):
            el = OxmlElement(tag); el.set(qn("w:val"), val); numPr.append(el)
        pPr.find(qn("w:pStyle")).addnext(numPr)
        par.paragraph_format.space_after = Pt(2)
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if isinstance(it, tuple):
            par.add_run(it[0]).bold = True
            par.add_run(it[1])
        else:
            par.add_run(it)
    doc.add_paragraph(style="Estilo4")


def sombrear(celda, color):
    tc = celda._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color)
    tc.append(sh)


def bordes(t):
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4"); el.set(qn("w:color"), "808080")
        b.append(el)
    tblPr.append(b)


def tabla(cab, filas, resaltar=None, tam=9, anchos=None):
    t = doc.add_table(rows=1, cols=len(cab))
    bordes(t)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    trPr = t.rows[0]._tr.get_or_add_trPr()
    rep = OxmlElement("w:tblHeader"); rep.set(qn("w:val"), "true"); trPr.append(rep)
    for c, txt in zip(t.rows[0].cells, cab):
        c.text = ""
        run = c.paragraphs[0].add_run(txt); run.bold = True; run.font.size = Pt(tam)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        c.paragraphs[0].paragraph_format.space_after = Pt(1)
        sombrear(c, "C00000")
    for i, f in enumerate(filas):
        cells = t.add_row().cells
        for c, txt in zip(cells, f):
            c.text = ""
            run = c.paragraphs[0].add_run(str(txt)); run.font.size = Pt(tam)
            c.paragraphs[0].paragraph_format.space_after = Pt(1)
            if resaltar is not None and i == resaltar:
                run.bold = True; sombrear(c, "E2EFDA")
            elif i % 2:
                sombrear(c, "F2F2F2")
    if anchos:
        from docx.shared import Cm
        t.autofit = False
        for fila_ in t.rows:
            for c, a in zip(fila_.cells, anchos):
                c.width = Cm(a)
    doc.add_paragraph(style="Estilo4")
    return t


si = lambda b: "Sí" if b else "No"

# ------------------------------------------------------------------ Introducción y objetivo
h("Introducción")
p("La tienda online chilena de la Evaluación 3 ya contaba con un clasificador de comentarios (bueno, malo o neutro) "
  "basado en una red LSTM, pero solo funcionaba dentro de un notebook. El equipo de atención al cliente necesita que "
  "cada comentario del sitio web, las redes sociales y el marketplace se clasifique apenas llega, en un servidor "
  "modesto (1 vCPU y poca memoria) compartido con otros servicios.")
p("Este informe describe cómo llevamos ese modelo a producción: corregimos los problemas que traía el material de la "
  "Evaluación 3, medimos la línea base, aplicamos tres técnicas de optimización (cuantificación, poda y conversión a "
  "ONNX), elegimos una variante con nuestras propias mediciones, la implementamos como un servicio web y dejamos "
  "pruebas automáticas de integración continua que protegen su calidad. Todo el código, los modelos y las mediciones "
  "están en el repositorio " + (CI["repo"] if CI else "[enlace]") + ".")
h("Objetivo")
p("Implementar el modelo Deep Learning de clasificación de comentarios en modo de producción, considerando la "
  "velocidad de respuesta y la optimización de los recursos. Para ello:")
viñetas(["Medir la línea base y optimizar el modelo con cuantificación, poda y ONNX.",
         "Elegir la variante que cumpla los criterios de calidad (≤ 2 pp bajo la base), velocidad (p95 ≤ 20 ms) y "
         "recursos (≤ 50 % del TFLite float32).",
         "Generar un plan de acción para su despliegue, con responsables, riesgos, monitoreo y vuelta atrás.",
         "Implementar el modelo como un servicio en modo local y protegerlo con integración continua."])

# ------------------------------------------------------------------ 1. Punto de partida
eq = V["equipo"]
h("1. Punto de partida")
p("Todas las mediciones de este informe se hicieron en el siguiente equipo, con 1 hilo de CPU, "
  "un comentario por invocación, 30 invocaciones de calentamiento y 300 repeticiones medidas:")
viñetas([("CPU: ", f"{eq['cpu']} (8 núcleos; se limitó a 1 hilo)"), ("Memoria: ", f"{eq['ram_gb']} GB RAM"),
         ("Sistema operativo: ", "Windows 11 Pro (build 26300), Python 3.11.9"),
         ("Librerías: ", f"TensorFlow {V['versiones']['tensorflow']}, Keras {V['versiones']['keras']}, "
                         f"tf2onnx {V['versiones']['tf2onnx']}, ONNX Runtime {V['versiones']['onnxruntime']}")])
h("1.1 Correcciones necesarias antes de empezar", 2)
p("Al revisar el material de la Evaluación 3 encontramos tres problemas que había que resolver antes de medir:")
viñetas([
    ("El vectorizador no se había guardado. ", "Lo reconstruimos con el mismo split (test_size=0,15, stratify, "
     "random_state=42) y verificamos que el modelo .keras entregado reproduce el 100 % de accuracy informado sobre "
     "X_test con el CSV de 1.200 comentarios (script 00_verificar_modelo_eval3.py). Esta vez el vocabulario se guarda "
     "en vocabulario.json."),
    ("El dataset no coincidía con el informe. ", "El informe de la Evaluación 3 describe 1.230 comentarios "
     "(1.200 del generador + 30 escritos por la dupla), pero el CSV entregado tenía solo los 1.200 del generador, y el "
     ".keras se había entrenado con esos 1.200. Volvimos a escribir los 30 comentarios propios (10 por clase, con "
     "sarcasmo, negaciones y lenguaje coloquial; datos/comentarios_propios.csv) y armamos el dataset de 1.230 que "
     "describe el informe."),
    ("El orden de las clases. ", "El notebook entrena con malo=0, bueno=1, neutro=2. El código de referencia del "
     "servicio usa ['bueno', 'malo', 'neutro']: copiado tal cual, el servicio respondería «bueno» cuando el modelo dice "
     "«malo». En el servicio se usa CLASES = ['malo', 'bueno', 'neutro'] y una prueba de CI lo protege."),
])
p("Como el .keras entregado no conocía los 30 comentarios nuevos ni su vocabulario, se reprodujo el entrenamiento "
  "de la Evaluación 3 con exactamente el mismo código (misma arquitectura, semilla 42, 10 épocas, batch 32, "
  "validation_split 0,15) sobre el dataset de 1.230 (script 02_reproducir_eval3.py). No se cambió la arquitectura "
  "ni los hiperparámetros: solo se completó el dataset que la Evaluación 3 ya declaraba. Ese modelo es la línea base.")
h("1.2 Línea base", 2)
k, b = var["Keras .keras (original)"], var["TFLite float32 (línea base)"]
tabla(["Métrica", "Valor"], [
    ["Dataset / X_test", f"1.230 comentarios (410 por clase) / {V['n_test']} comentarios"],
    ["Accuracy sobre X_test", pct(V["acc_base"]) + " (1 error en 185)"],
    ["Parámetros", f"{E['parametros']:,}".replace(",", ".")],
    ["Tamaño .keras (incluye estado del optimizador Adam)", f"{f1(k['tam_kb'])} KB"],
    ["Tamaño TFLite float32 sin optimizar (referencia)", f"{f1(TB)} KB"],
    ["Latencia Keras (llamada directa) media / p95", f"{f2(k['lat_media_ms'])} / {f2(k['lat_p95_ms'])} ms"],
    ["Latencia TFLite float32 media / p95", f"{f3(b['lat_media_ms'])} / {f3(b['lat_p95_ms'])} ms"],
])
p("La latencia de Keras (≈60 ms) no se debe al modelo sino a la sobrecarga de ejecutar TensorFlow en modo "
  "eager para un solo comentario: el mismo modelo en TFLite tarda menos de 0,1 ms. El .keras pesa casi tres veces "
  "lo que pesa el TFLite porque guarda, además de los pesos, los dos momentos del optimizador Adam, que no sirven "
  "para predecir. Por eso la referencia de tamaño es el TFLite float32.")

# ------------------------------------------------------------------ 2. Optimización
h("2. Optimización")
h("2.1 Cuantificación post-entrenamiento (TFLite)", 2)
p("Se clonó el modelo con tamaño de lote fijo = 1 (la LSTM con lote dinámico no se convierte a TFLite) y se "
  "convirtió con tf.lite.Optimize.DEFAULT (dynamic range: pesos en int8, activaciones en float) y, como variante "
  "opcional, con float16. Ambas se evaluaron en todo X_test con el intérprete de TFLite.")
dr, f16 = var["TFLite dynamic range (int8)"], var["TFLite float16"]
tabla(["Variante", "Accuracy", "Tamaño", "% de la base", "p95"], [
    ["TFLite float32", pct(b["accuracy"]), f"{f1(b['tam_kb'])} KB", "100 %", f"{f3(b['lat_p95_ms'])} ms"],
    ["TFLite dynamic range", pct(dr["accuracy"]), f"{f1(dr['tam_kb'])} KB", f"{dr['tam_kb'] / TB * 100:.0f} %",
     f"{f3(dr['lat_p95_ms'])} ms"],
    ["TFLite float16", pct(f16["accuracy"]), f"{f1(f16['tam_kb'])} KB", f"{f16['tam_kb'] / TB * 100:.0f} %",
     f"{f3(f16['lat_p95_ms'])} ms"],
])
p("La cuantificación dynamic range reduce el tamaño a un tercio sin perder accuracy, pero la latencia no cambia: "
  "el modelo es tan pequeño que el tiempo se va en la sobrecarga fija de cada invocación (ver análisis a).")
h("2.2 Poda por magnitud con fine-tuning", 2)
p("Se pusieron en cero los pesos de menor valor absoluto de las matrices (embedding, kernels de la LSTM y de las "
  "capas densas; los sesgos no se podan) en tres niveles: 50 %, 80 % y 95 %. Luego se hicieron 3 épocas de "
  "fine-tuning, volviendo a aplicar la máscara después de cada una para que los pesos podados sigan en cero.")
filas = []
for s in (50, 80, 95):
    r = var[f"Poda {s}% + fine-tuning (TFLite f32)"]
    filas.append([f"{s} %", pct(r["sparsity_matrices"]), pct(r["acc_sin_ft"]), pct(r["acc_con_ft"]),
                  f"{f1(r['keras_kb'])} / {f1(r['keras_gzip_kb'])}", f"{f1(r['tam_kb'])} / {f1(r['gzip_kb'])}",
                  f"{f3(r['lat_p95_ms'])} ms"])
tabla(["Poda", "Sparsity real (matrices)", "Acc. sin fine-tuning", "Acc. con fine-tuning",
       ".keras KB (disco / gzip)", "TFLite f32 KB (disco / gzip)", "p95 TFLite"], filas)
p("La sparsity obtenida es la pedida (50,0 %, 80,0 % y 95,0 % de las matrices). El tamaño en disco no baja nada: "
  "un cero en float32 ocupa los mismos 4 bytes que cualquier otro número. Solo al comprimir con gzip se nota el "
  "ahorro (TFLite de 144 KB a 45 KB con poda al 80 %). La latencia tampoco cambia, porque la multiplicación "
  "de matrices densas hace las mismas operaciones aunque haya ceros. Sin fine-tuning, la poda al 80 % cae a "
  f"{pct(var['Poda 80% + fine-tuning (TFLite f32)']['acc_sin_ft'])} y la de 95 % a "
  f"{pct(var['Poda 95% + fine-tuning (TFLite f32)']['acc_sin_ft'])}, que es el nivel del azar con 3 clases (33 %).")
h("2.3 Conversión a ONNX", 2)
o = var["ONNX float32 (ONNX Runtime)"]
p("Como tf2onnx.convert.from_keras falla con Keras 3, se exportó con tf2onnx.convert.from_function (opset 17, "
  "entrada «entrada» de forma (None, 20) int32) y se ejecutó con ONNX Runtime en CPU con 1 hilo. El modelo ONNX "
  f"predice la misma clase que Keras en los {V['n_test']} comentarios de X_test (diferencia máxima de probabilidad "
  f"{o['max_dif_prob']:.1e}). Además se aplicó la cuantificación dinámica int8 de ONNX Runtime (quantize_dynamic): "
  "también predice la misma clase que Keras en todo X_test (diferencia máxima de probabilidad "
  f"{f3(e['max_dif_prob'])}).")

# ------------------------------------------------------------------ 3. Comparación
h("3. Comparación y decisión")
orden = ["Keras .keras (original)", "TFLite float32 (línea base)", "TFLite dynamic range (int8)", "TFLite float16",
         "Poda 50% + fine-tuning (TFLite f32)", "Poda 80% + fine-tuning (TFLite f32)",
         "Poda 95% + fine-tuning (TFLite f32)", "ONNX float32 (ONNX Runtime)", ELEGIDA]
filas = []
for n in orden:
    r = var[n]
    filas.append([n, pct(r["accuracy"]), f"{r['delta_pp']:+.2f}".replace(".", ","), f1(r["tam_kb"]),
                  f3(r["lat_media_ms"]), f3(r["lat_p95_ms"]), si(r["cumple_calidad"]), si(r["cumple_velocidad"]),
                  si(r["cumple_recursos"])])
tabla(["Variante", "Accuracy X_test", "Δ pp", "Tamaño KB", "Lat. media ms", "Lat. p95 ms", "Calidad (≥ −2 pp)",
       "Velocidad (p95 ≤ 20 ms)", f"Recursos (≤ {f1(TB / 2)} KB)"], filas, resaltar=orden.index(ELEGIDA), tam=8)
p("Tamaño = archivo de inferencia en disco. Las variantes podadas se midieron en TFLite float32. Equipo: AMD Ryzen 7 "
  "3700X, 1 hilo.").runs[0].font.size = Pt(9)
p(f"Cumplen los tres criterios dos variantes: TFLite dynamic range ({f1(dr['tam_kb'])} KB, p95 "
  f"{f3(dr['lat_p95_ms'])} ms) y ONNX int8 ({f1(e['tam_kb'])} KB, p95 {f3(e['lat_p95_ms'])} ms). "
  "La poda al 80 % queda fuera por calidad (−2,16 pp) y ninguna poda cumple recursos, porque no reduce el archivo.",
  "Variante elegida: ONNX + cuantización dinámica int8. ")
p("TFLite dynamic range es algo más pequeño y rápido, pero ambas están muy por debajo de los umbrales (≈0,7 ms frente "
  "a 20 ms). Lo que decide es el servidor: 1 vCPU, poca memoria y compartido con otros servicios. Para ejecutar "
  "TFLite en Python hay que instalar TensorFlow; para ONNX basta ONNX Runtime. Lo medimos:")
tabla(["Runtime de inferencia", "RAM del proceso (modelo cargado)", "Tamaño de la librería instalada"], [
    ["ONNX Runtime + FastAPI (servicio elegido)", f"{f1(M['onnx_runtime']['rss_mb'])} MB",
     f"{M['onnx_runtime']['dependencia_mb']} MB"],
    ["TensorFlow (intérprete TFLite)", f"{f1(M['tensorflow_tflite']['rss_mb'])} MB",
     f"{M['tensorflow_tflite']['dependencia_mb']:,} MB".replace(",", ".")],
])
p("El servicio con ONNX usa unas 4,6 veces menos memoria y su dependencia es 28 veces más liviana, lo que también "
  "acelera la construcción de la imagen y el CI. Además, ONNX es un formato estándar: el mismo archivo se puede "
  "servir desde Python, Java, C# o el navegador (onnxruntime-web) sin depender de la librería de entrenamiento.")

# ------------------------------------------------------------------ 4. Plan de acción
h("4. Plan de acción de implementación")
h("4.1 Alternativas de despliegue", 2)
tabla(["Criterio", "Servidor local de la tienda (contenedor Docker)",
       "Nube: servicio de ML gestionado (p. ej. Vertex AI / SageMaker)", "Edge (navegador, onnxruntime-web)"], [
    ["Latencia", "≈1 ms de inferencia + red interna; sin salir de la red", "Inferencia rápida + 30–150 ms de ida y vuelta "
     "a la región; arranque en frío si escala a cero", "La menor (en el equipo del cliente), pero solo cubre el sitio web"],
    ["Costo", "Sin costo adicional: usa el servidor existente", "Pago por hora de endpoint o por solicitud; sube en "
     "campañas de descuento", "Sin costo de servidor; descarga de 66 KB + runtime por usuario"],
    ["Privacidad", "Los comentarios no salen de la tienda", "Datos personales salen a un tercero: requiere contrato y "
     "evaluar ubicación de los datos (Ley 19.628 y Ley 21.719)", "El texto no sale del equipo, pero el resultado debe "
     "enviarse igual al servidor para priorizar"],
    ["Disponibilidad", "Depende de un único servidor (punto único de falla)", "Alta, con escalado automático y SLA",
     "No aplica a redes sociales ni marketplace, que llegan al servidor"],
    ["Mantención", "La dupla actualiza el contenedor; CI + despliegue simple", "Menor operación, pero dependencia del "
     "proveedor y de su consola", "Versionar el modelo en el front; difícil asegurar que todos usen la última versión"],
])
p("Recomendación: servidor local en un contenedor Docker, con un servicio en la nube como plan de contingencia. ",
  None).runs[0].bold = True
p("El modelo ONNX int8 responde en menos de 1 ms con 78 MB de RAM, así que cabe holgadamente en la vCPU compartida "
  "aun en días de campaña: con 1 ms por comentario, un solo proceso atiende cientos de comentarios por segundo, muy "
  "por encima de los cientos diarios que recibe la tienda. Mantiene los datos de los clientes dentro de la empresa "
  "y no agrega costo. El edge no sirve como solución principal porque los comentarios de redes sociales y "
  "marketplace no pasan por el navegador del cliente. La misma imagen Docker puede desplegarse en un servicio de "
  "contenedores en la nube (p. ej. Cloud Run) si el servidor falla o se satura.")
h("4.2 Para qué sirve ONNX frente al formato de cada librería", 2)
p("Un .keras solo lo entiende Keras/TensorFlow y obliga a instalar toda la librería de entrenamiento para responder "
  "un comentario. ONNX es un formato de intercambio abierto: describe el grafo y los pesos de forma estándar, así que "
  "el modelo entrenado en Keras se ejecuta con un runtime liviano y optimizado (ONNX Runtime) en distintos lenguajes "
  "y equipos, y permite optimizaciones propias del runtime como la cuantificación int8. Separa a quien entrena de "
  "quien sirve el modelo y evita quedar amarrados a una librería o versión.")
h("4.3 Pasos y responsables", 2)
p("Cada paso queda a cargo de ambos integrantes; se indica quién lo lidera y quién lo revisa.")
tabla(["#", "Paso", "Lidera", "Revisa", "Resultado"], [
    ["1", "Reconstruir vectorizador, completar dataset y reproducir la línea base", "Matías Gómez", "Roberto Mardones",
     "modelo_base.keras, vocabulario.json"],
    ["2", "Aplicar cuantificación, poda y ONNX; medir todas las variantes", "Roberto Mardones", "Matías Gómez",
     "variantes.json, tabla comparativa"],
    ["3", "Elegir la variante con los criterios de aceptación", "Matías Gómez", "Roberto Mardones", "Decisión justificada"],
    ["4", "Implementar el servicio FastAPI y verificar el vectorizado", "Roberto Mardones", "Matías Gómez",
     "servicio/app.py"],
    ["5", "Pruebas automáticas y pipeline de CI en GitHub Actions", "Matías Gómez", "Roberto Mardones",
     "tests/, ci.yml"],
    ["6", "Contenedor Docker y despliegue en el servidor de la tienda", "Roberto Mardones", "Matías Gómez",
     "Servicio en producción"],
    ["7", "Integrar sitio web, redes sociales y marketplace con /clasificar", "Matías Gómez", "Roberto Mardones",
     "Clasificación automática al recibir cada comentario"],
    ["8", "Monitoreo, alertas y procedimiento de vuelta atrás", "Roberto Mardones", "Matías Gómez",
     "Panel de métricas y guía de rollback"],
], anchos=[0.8, 7.0, 2.8, 2.8, 3.2])
h("4.4 Riesgos principales", 2)
viñetas([
    ("Diferencias de vectorizado entre entrenamiento y servicio: ", "mitigado con una prueba de CI que compara 195 "
     "casos contra TextVectorization."),
    ("Orden de clases equivocado: ", "mitigado con pruebas de accuracy sobre un subconjunto fijo de X_test."),
    ("Saturación del servidor compartido en campañas: ", "1 hilo, límite de memoria del contenedor y plan de "
     "contingencia en la nube."),
    ("Comentarios distintos al dataset (sarcasmo, jerga, palabras nuevas): ", "el modelo acierta 6 de 10 comentarios "
     "propios; se monitorea la proporción de palabras desconocidas y se revisa una muestra a mano."),
    ("Versión nueva peor que la anterior: ", "el CI bloquea modelos que no cumplen los umbrales y existe vuelta atrás."),
])
h("4.5 Monitoreo en operación", 2)
viñetas([
    "Latencia p95 y tasa de errores (HTTP 4xx/5xx) del endpoint, con alerta si p95 supera 20 ms.",
    "Distribución de clases predichas por día: un salto brusco (p. ej. muchos más «malo») indica un problema real o "
    "un error del modelo.",
    "Proporción de palabras desconocidas ([UNK]) por comentario: si sube, el lenguaje de los clientes cambió (deriva) "
    "y hay que reentrenar.",
    "Confianza media (probabilidad máxima): si baja, el modelo está viendo textos que no conoce.",
    "Revisión humana semanal de una muestra (p. ej. 50 comentarios) para estimar la accuracy real en producción.",
])
h("4.6 Vuelta a una versión anterior", 2)
p("Cada versión del modelo se publica con una etiqueta de git (v1.0, v1.1, …) y una imagen Docker con la misma "
  "etiqueta. La ruta del modelo se lee de la variable de entorno MODELO_ONNX. Si una versión nueva falla (alertas "
  "de latencia, distribución de clases anómala o quejas del equipo de atención), se vuelve a desplegar la imagen "
  "de la etiqueta anterior, lo que toma menos de un minuto y no requiere reentrenar. El endpoint /salud informa qué "
  "modelo está cargado, para confirmar la vuelta atrás.")

# ------------------------------------------------------------------ 5. Implementación y CI
h("5. Implementación e integración continua")
h("5.1 Servicio", 2)
p("El servicio (servicio/app.py) usa FastAPI y ONNX Runtime con 1 hilo, y no depende de TensorFlow:")
viñetas([
    ("GET /salud: ", f"devuelve {json.dumps(S['salud'], ensure_ascii=False)}."),
    ("POST /clasificar: ", "recibe {\"texto\": \"...\"} y devuelve la clase y las probabilidades de las tres clases."),
    ("Entradas inválidas: ", f"un texto vacío, solo con espacios, sin el campo o de más de 1.000 caracteres devuelve "
     f"HTTP 422 con el motivo (texto vacío → {S['vacio']['status']}, solo espacios → {S['espacios']['status']})."),
    ("Vectorizado: ", "lee vocabulario.json (salida de get_vocabulary()), pasa a minúsculas, elimina la misma "
     "puntuación ASCII que Keras, separa por espacios, reemplaza palabras desconocidas por 1 ([UNK]) y rellena con 0 "
     "hasta 20 posiciones."),
])
h("5.2 Verificación del vectorizado", 2)
p(f"Se comparó el vectorizado del servicio con TextVectorization en {S['vectorizado_total']} textos: los 185 "
  f"de X_test y 10 casos especiales con tildes, ñ, ¡ ¿, puntos suspensivos, comillas tipográficas, emojis, "
  f"espacios múltiples y textos de más de 20 palabras. Resultado: {S['vectorizado_identicos']} de "
  f"{S['vectorizado_total']} idénticos. Un detalle importante: Keras solo elimina la puntuación ASCII, así que "
  "«¡excelente» queda como una palabra distinta de «excelente». El servicio replica exactamente ese comportamiento "
  "(si lo «mejoráramos» limpiando también ¡ y ¿, el servicio dejaría de coincidir con el entrenamiento). Estos "
  "vectores esperados quedaron guardados y se verifican en cada ejecución del CI.")
h("5.3 Prueba con los comentarios propios de la Evaluación 3", 2)
filas = [[str(i), c["texto"], c["esperado"], c["clase"], f2(max(c["probabilidades"].values())),
          "✔" if c["clase"] == c["esperado"] else "✘"] for i, c in enumerate(S["comentarios_propios"], 1)]
tabla(["#", "Comentario", "Esperado", "Servicio", "Prob.", ""], filas, tam=8, anchos=[0.8, 9.5, 1.9, 1.9, 1.3, 0.8])
ac = sum(c["clase"] == c["esperado"] for c in S["comentarios_propios"])
p(f"El servicio acierta {ac} de 10 (en la Evaluación 3, el modelo de 1.200 comentarios acertó 5). Mejoró en los "
  "casos con negación como «No está mal…» gracias a los 30 comentarios propios, pero sigue fallando con el sarcasmo "
  "(#7) y con frases donde una palabra muy negativa queda al inicio (#5 «Pésimo…», #9 «No esperaba mucho…»). Es "
  "una limitación del dataset, no del despliegue: el servicio da las mismas clases que el modelo en Keras.")
h("5.4 Pruebas automáticas y pipeline", 2)
p("El repositorio ejecuta pytest en GitHub Actions en cada push y pull request (.github/workflows/ci.yml). Las "
  "pruebas verifican:")
tabla(["Prueba", "Umbral", "Justificación"], [
    ["Formato de respuesta y /salud", "Clase válida, 3 probabilidades que suman 1", "Contrato con el sitio web, "
     "redes y marketplace"],
    ["Entradas inválidas", "HTTP 422", "Texto vacío, solo espacios, sin campo, > 1.000 caracteres"],
    ["Vectorizado = TextVectorization", "195 de 195 idénticos", "Evita la causa más común de que el servicio "
     "clasifique peor que el notebook"],
    ["Accuracy en 60 comentarios fijos de X_test (20 por clase)", "≥ 97 %", "Base 99,46 % − 2 pp = 97,46 %; "
     "tolera a lo más 1 error en 60"],
    ["Latencia p95 extremo a extremo (200 solicitudes)", "≤ 20 ms", "Criterio de aceptación; incluye HTTP y "
     "vectorizado, así que es más exigente"],
    ["Tamaño de modelo.onnx", "≤ 82 KB", "50 % del TFLite float32 de la línea base (163,7 KB)"],
])
if CI:
    p("Evidencia de ejecución exitosa: ", None).alignment = WD_ALIGN_PARAGRAPH.LEFT; doc.paragraphs[-1].add_run(CI["exito"]["url"])
    for linea in CI["exito"]["resumen"]:
        p(linea).runs[0].font.size = Pt(9)
    p("Evidencia de ejecución fallida provocada a propósito: ", None).alignment = WD_ALIGN_PARAGRAPH.LEFT
    doc.paragraphs[-1].add_run(CI["fallo"]["url"])
    p(CI["fallo"]["descripcion"])
    for linea in CI["fallo"]["resumen"]:
        p(linea).runs[0].font.size = Pt(9)
    p("Vuelta a la versión correcta: ", None).alignment = WD_ALIGN_PARAGRAPH.LEFT; doc.paragraphs[-1].add_run(CI["vuelta"]["url"])
else:
    p("[pendiente: enlaces y capturas de la ejecución exitosa y de la fallida en GitHub Actions]")

# ------------------------------------------------------------------ 6. Análisis
h("6. Análisis")
h("a) Cuantificación", 2)
p("La cuantificación guarda los pesos con menos bits: en dynamic range pasan de float32 (4 bytes) a int8 (1 byte) "
  "y se vuelven a convertir a decimal al calcular. Se sacrifica precisión numérica: cada peso queda redondeado a "
  "uno de 256 valores posibles, lo que puede mover un poco las probabilidades (en ONNX int8 la diferencia máxima "
  "fue de 0,015) y, en modelos sensibles, cambiar alguna predicción. En nuestro caso el tamaño bajó de 163,7 a "
  "55,5 KB sin perder accuracy, pero la latencia quedó igual (0,079 ms). Esto pasa porque el modelo es muy "
  "pequeño (38.851 parámetros): casi todo el tiempo de una predicción se va en costos fijos, como copiar la entrada, "
  "llamar al intérprete y recorrer los 20 pasos de la LSTM, que son secuenciales. Además los pesos ya caben en la "
  "memoria caché de la CPU, así que achicarlos no ahorra accesos a memoria. La cuantificación acelera de verdad "
  "cuando el modelo es grande y el cuello de botella es mover millones de pesos.")
h("b) Poda", 2)
p("Podar al 80 % significa poner el 80 % de los pesos en cero, no eliminarlos: la matriz sigue teniendo el mismo "
  "tamaño y cada cero ocupa 4 bytes como cualquier otro número. Por eso el archivo pesó lo mismo (164 KB en TFLite) "
  "y solo bajó al comprimirlo con gzip (45 KB), porque muchos ceros seguidos se comprimen muy bien. Tampoco responde "
  "más rápido, porque la CPU multiplica la matriz completa, ceros incluidos; para ganar velocidad se necesitaría un "
  "formato disperso o eliminar neuronas completas (poda estructurada). Sin fine-tuning el accuracy se cae (70,8 % "
  "al 80 % y 33,5 % al 95 %, que es adivinar entre 3 clases) porque los pesos que quedan fueron entrenados para "
  "trabajar junto a los que se borraron: la red pierde de golpe gran parte de lo que aprendió y las salidas "
  "terminan dominadas por los sesgos, que apuntan siempre a la misma clase. El fine-tuning deja que los pesos "
  "restantes se reacomoden y recupera casi todo (97,3 % al 80 %).")
h("c) Si el modelo clasifica bien en el notebook pero peor en el servicio", 2)
p("Lo más probable es que el servicio no le esté entregando al modelo lo mismo que recibió al entrenar. Por "
  "ejemplo: un vectorizado distinto (no pasar a minúsculas, limpiar ¡ y ¿ que Keras no limpia, otro largo de "
  "secuencia o rellenar al revés), un vocabulario de otra versión del entrenamiento, un orden de clases distinto "
  "(justo el error que traía el código de referencia), cargar otro archivo de modelo, o un cambio de versión de la "
  "librería. También puede ser que los comentarios reales sean distintos a los del dataset.")
p("La integración continua detecta lo que se puede comparar con un resultado conocido: diferencias de vectorizado "
  "(lo compara con TextVectorization), un orden de clases o un modelo equivocado (baja el accuracy del subconjunto "
  "fijo), un modelo más lento o más grande, y respuestas con formato incorrecto. No detecta problemas que solo "
  "aparecen con datos reales: el cambio en la forma de escribir de los clientes (deriva), el sarcasmo, la carga real "
  "del servidor compartido en una campaña o que el subconjunto fijo no represente bien la realidad. Para eso está "
  "el monitoreo en operación.")

# ------------------------------------------------------------------ 7. Conclusión
h("Conclusiones")
p("Aprendimos que entre un modelo que funciona en un notebook y uno en producción hay mucho más que el accuracy: "
  "medir en vez de suponer (la cuantificación redujo el tamaño a un tercio pero no la latencia, y la poda no redujo "
  "ni lo uno ni lo otro), cuidar detalles como el vectorizado y el orden de las clases, y elegir según el servidor "
  "real (ONNX Runtime usa 4,6 veces menos memoria que TensorFlow). Con más tiempo mejoraríamos el dataset con "
  "comentarios reales para enfrentar el sarcasmo, probaríamos poda estructurada y dejaríamos el despliegue en Docker "
  "automatizado desde el mismo pipeline.")

h("Referencias bibliográficas")
for r_ in [
    "FastAPI. (2026). FastAPI documentation. Recuperado de https://fastapi.tiangolo.com",
    "Han, S., Pool, J., Tran, J. y Dally, W. (2015). Learning both weights and connections for efficient neural "
    "networks. Advances in Neural Information Processing Systems, 28.",
    "Jacob, B., Kligys, S., Chen, B., Zhu, M., Tang, M., Howard, A., Adam, H. y Kalenichenko, D. (2018). Quantization "
    "and training of neural networks for efficient integer-arithmetic-only inference. Proceedings of the IEEE "
    "Conference on Computer Vision and Pattern Recognition, 2704–2713.",
    "Microsoft. (2026). ONNX Runtime: Quantize ONNX models. Recuperado de https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html",
    "ONNX. (2026). Open Neural Network Exchange. Recuperado de https://onnx.ai",
    "TensorFlow. (2026). Post-training quantization. Recuperado de https://ai.google.dev/edge/litert/models/post_training_quantization",
    "tf2onnx. (2026). Convert TensorFlow, Keras, Tensorflow.js and Tflite models to ONNX. Recuperado de https://github.com/onnx/tensorflow-onnx",
]:
    par = p(r_)
    par.paragraph_format.left_indent = Pt(28)
    par.paragraph_format.first_line_indent = Pt(-28)
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT

salida = os.path.join(os.path.dirname(RESULTADOS), "Informe Evaluacion 4 - Mardones Gomez.docx")
doc.save(salida)
print("Informe:", salida)
