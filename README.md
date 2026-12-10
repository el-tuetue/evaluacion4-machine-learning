# Evaluación 4 – Clasificador de comentarios en producción

Machine Learning (TIEL26) · INACAP · Roberto Mardones y Matías Gómez

El modelo LSTM de la Evaluación 3 (bueno / malo / neutro) llevado a producción: medido, optimizado
(cuantificación, poda y ONNX), servido con FastAPI + ONNX Runtime y protegido con integración continua.

## Variante en producción

**ONNX + cuantización dinámica int8** (`servicio/modelo.onnx`), ejecutada con ONNX Runtime y 1 hilo.

| Criterio | Exigido | Obtenido |
|---|---|---|
| Calidad | ≥ base − 2 pp | 99,46 % (igual a la base) |
| Velocidad | p95 ≤ 20 ms | 0,71 ms |
| Recursos | ≤ 50 % de TFLite f32 (163,7 KB) | 66,3 KB (40 %) |

Todas las mediciones (equipo: AMD Ryzen 7 3700X, 16 GB RAM, Windows 11) están en
`resultados/variantes.json` y la tabla completa en el informe.

## Estructura

```
datos/            dataset (1.200 del generador + 30 propios = 1.230) y archivos de la Evaluación 3
modelos/          modelo base, variantes TFLite, podadas y ONNX, vocabulario.json
resultados/       mediciones en JSON
servicio/         app.py (FastAPI), modelo.onnx, vocabulario.json, tests/
00_ ... 05_*.py   pasos reproducibles (verificar, dataset, entrenar, optimizar, servicio, memoria)
.github/workflows/ci.yml   pruebas automáticas en cada push
```

## Ejecutar el servicio

```bash
cd servicio
pip install -r requirements.txt
uvicorn app:app --port 8000
```

```bash
curl -X POST localhost:8000/clasificar -H "Content-Type: application/json" \
     -d '{"texto": "llegó roto y nadie responde"}'
# {"clase":"malo","probabilidades":{"malo":0.99,"bueno":0.0,"neutro":0.0}}
curl localhost:8000/salud
```

Un texto vacío o solo con espacios devuelve **422** con el motivo del rechazo.

## Pruebas

```bash
cd servicio && pytest -q
```

Verifican: formato de respuesta, rechazo de entradas inválidas, que el vectorizado sin TensorFlow
es idéntico a `TextVectorization` (195 casos), accuracy ≥ 97 % sobre 60 comentarios fijos de
X_test, latencia p95 ≤ 20 ms y tamaño del modelo ≤ 82 KB.

## Reproducir las mediciones

```bash
pip install -r requirements-dev.txt
python 00_verificar_modelo_eval3.py   # el .keras entregado reproduce 100 % con el CSV de 1.200
python 01_construir_dataset.py        # 1.200 + 30 comentarios propios
python 02_reproducir_eval3.py         # mismo entrenamiento de la Evaluación 3, guarda el vocabulario
python 03_optimizar_y_medir.py        # línea base, TFLite, poda, ONNX
python 04_preparar_servicio.py        # copia la variante al servicio y verifica el vectorizado
python 05_medir_memoria.py onnx       # RAM del proceso de inferencia
```
