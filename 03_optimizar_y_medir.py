"""Paso 3: línea base + tres técnicas de optimización (cuantificación TFLite, poda por magnitud
y ONNX), todas medidas con las mismas métricas, con 1 hilo de CPU y un comentario por invocación."""
import os

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ["OMP_NUM_THREADS"] = "1"
import gzip
import json

import numpy as np
import tensorflow as tf

tf.config.threading.set_intra_op_parallelism_threads(1)
tf.config.threading.set_inter_op_parallelism_threads(1)
import keras
import onnxruntime as ort
from keras import layers, models

from comun import DATOS, MODELOS, equipo, guardar_json, medir_latencia

keras.utils.set_random_seed(42)
d = np.load(os.path.join(DATOS, "split_vectorizado.npz"), allow_pickle=True)
X_train, y_train, X_test, y_test = d["X_train"], d["y_train"], d["X_test"], d["y_test"]
ruta = lambda n: os.path.join(MODELOS, n)
kb = lambda p: os.path.getsize(p) / 1024
gz_kb = lambda p: len(gzip.compress(open(p, "rb").read(), 9)) / 1024

base = keras.models.load_model(ruta("modelo_base.keras"))
pred_base = base.predict(X_test, verbose=0).argmax(1)
acc_base = float(np.mean(pred_base == y_test))
filas = []


def fila(nombre, acc, tam_kb, lat, extra=None, gz=None):
    r = {"variante": nombre, "accuracy": acc, "delta_pp": (acc - acc_base) * 100,
         "tam_kb": tam_kb, "gzip_kb": gz, "lat_media_ms": lat[0], "lat_p95_ms": lat[1]}
    r.update(extra or {})
    filas.append(r)
    print(f"{nombre:38s} acc={acc:.4f} tam={tam_kb:7.1f}KB p95={lat[1]:.3f}ms {extra or ''}")


# ---------------------------------------------------------------- TFLite
def a_lote_fijo(m):
    """La LSTM con batch dinámico no convierte a TFLite: se clona con batch fijo = 1."""
    fijo = models.Sequential([layers.Input(shape=(20,), batch_size=1, dtype="int32"),
                              *[type(l).from_config(l.get_config()) for l in m.layers]])
    fijo.set_weights(m.get_weights())
    return fijo


def a_tflite(m, nombre, modo=None):
    conv = tf.lite.TFLiteConverter.from_keras_model(a_lote_fijo(m))
    if modo in ("dr", "f16"):
        conv.optimizations = [tf.lite.Optimize.DEFAULT]
    if modo == "f16":
        conv.target_spec.supported_types = [tf.float16]
    p = ruta(nombre)
    open(p, "wb").write(conv.convert())
    return p


def predictor_tflite(p):
    it = tf.lite.Interpreter(model_path=p, num_threads=1)
    it.allocate_tensors()
    i_in, i_out = it.get_input_details()[0]["index"], it.get_output_details()[0]["index"]

    def f(x):
        it.set_tensor(i_in, x.astype(np.int32)); it.invoke()
        return it.get_tensor(i_out)
    return f


def evaluar(f):
    return np.array([f(x[None, :])[0].argmax() for x in X_test])


def medir_tflite(nombre_var, p, extra=None, gz=False):
    f = predictor_tflite(p)
    pred = evaluar(f)
    fila(nombre_var, float(np.mean(pred == y_test)), kb(p), medir_latencia(f, X_test),
         extra, gz_kb(p) if gz else None)
    return pred


# 1) Línea base ---------------------------------------------------------
keras_call = lambda x: base(x, training=False)
fila("Keras .keras (original)", acc_base, kb(ruta("modelo_base.keras")),
     medir_latencia(keras_call, X_test), {"parametros": int(base.count_params())},
     gz_kb(ruta("modelo_base.keras")))
p_f32 = a_tflite(base, "base_f32.tflite")
medir_tflite("TFLite float32 (línea base)", p_f32, {"parametros": int(base.count_params())}, gz=True)
TAM_BASE = kb(p_f32)

# 2a) Cuantificación ----------------------------------------------------
medir_tflite("TFLite dynamic range (int8)", a_tflite(base, "base_dr.tflite", "dr"), gz=True)
medir_tflite("TFLite float16", a_tflite(base, "base_f16.tflite", "f16"), gz=True)


# 2b) Poda por magnitud con fine-tuning ---------------------------------
def podar(m, sparsity):
    nuevos, masks = [], []
    for w in m.get_weights():
        if w.ndim >= 2:  # solo matrices (embedding, kernels), no sesgos
            mask = (np.abs(w) > np.quantile(np.abs(w), sparsity)).astype("float32")
        else:
            mask = np.ones_like(w)
        nuevos.append(w * mask); masks.append(mask)
    m.set_weights(nuevos)
    return masks


def sparsity_real(m):
    ws = m.get_weights()
    mat = [w for w in ws if w.ndim >= 2]
    return (float(sum((w == 0).sum() for w in mat) / sum(w.size for w in mat)),
            float(sum((w == 0).sum() for w in ws) / sum(w.size for w in ws)))


for s in (0.5, 0.8, 0.95):
    pct = int(s * 100)
    m = keras.models.clone_model(base); m.set_weights(base.get_weights())
    m.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    masks = podar(m, s)
    acc_sin = float(np.mean(m.predict(X_test, verbose=0).argmax(1) == y_test))
    for _ in range(3):  # fine-tuning conservando la poda
        m.fit(X_train, y_train, epochs=1, batch_size=32, verbose=0)
        m.set_weights([w * k for w, k in zip(m.get_weights(), masks)])
    acc_con = float(np.mean(m.predict(X_test, verbose=0).argmax(1) == y_test))
    sp_mat, sp_tot = sparsity_real(m)
    p_k = ruta(f"podado_{pct}.keras"); m.save(p_k)
    # Versión sin fine-tuning (para el CI fallido y la pregunta b)
    m0 = keras.models.clone_model(base); m0.set_weights(base.get_weights()); podar(m0, s)
    m0.save(ruta(f"podado_{pct}_sin_ft.keras"))
    p_t = a_tflite(m, f"podado_{pct}_f32.tflite")
    extra = {"acc_sin_ft": acc_sin, "acc_con_ft": acc_con, "sparsity_matrices": sp_mat,
             "sparsity_total": sp_tot, "keras_kb": kb(p_k), "keras_gzip_kb": gz_kb(p_k)}
    medir_tflite(f"Poda {pct}% + fine-tuning (TFLite f32)", p_t, extra, gz=True)

# 2c) ONNX --------------------------------------------------------------
import tf2onnx
from onnxruntime.quantization import QuantType, quantize_dynamic


def a_onnx(m, nombre):
    @tf.function(input_signature=[tf.TensorSpec((None, 20), tf.int32, name="entrada")])
    def f(x):
        return m(x, training=False)
    p = ruta(nombre)
    tf2onnx.convert.from_function(f, input_signature=f.input_signature, opset=17, output_path=p)
    return p


def predictor_onnx(p):
    o = ort.SessionOptions(); o.intra_op_num_threads = 1; o.inter_op_num_threads = 1
    s = ort.InferenceSession(p, o, providers=["CPUExecutionProvider"])
    nombre_in = s.get_inputs()[0].name
    return lambda x: s.run(None, {nombre_in: x.astype(np.int32)})[0], s


def medir_onnx(nombre_var, p, verificar=True):
    f, s = predictor_onnx(p)
    probs = f(X_test)  # todo X_test en un lote, para la verificación de clase
    pred = probs.argmax(1)
    extra = {"misma_clase_que_keras": bool((pred == pred_base).all()),
             "max_dif_prob": float(np.abs(probs - base.predict(X_test, verbose=0)).max())}
    fila(nombre_var, float(np.mean(pred == y_test)), kb(p), medir_latencia(f, X_test), extra, gz_kb(p))


p_onnx = a_onnx(base, "modelo_f32.onnx")
medir_onnx("ONNX float32 (ONNX Runtime)", p_onnx)
p_q = ruta("modelo_int8.onnx")
quantize_dynamic(p_onnx, p_q, weight_type=QuantType.QInt8)
medir_onnx("ONNX + cuantización dinámica int8", p_q)
# Modelo deliberadamente dañado para demostrar el CI fallido (poda 95 % sin fine-tuning)
m95 = keras.models.load_model(ruta("podado_95_sin_ft.keras"))
medir_onnx("ONNX poda 95% sin fine-tuning (para CI)", a_onnx(m95, "modelo_podado95_sin_ft.onnx"))

# Criterios de aceptación ---------------------------------------------
for r in filas:
    r["cumple_calidad"] = r["delta_pp"] >= -2.0
    r["cumple_velocidad"] = r["lat_p95_ms"] <= 20.0
    r["cumple_recursos"] = r["tam_kb"] <= 0.5 * TAM_BASE
    r["cumple_todo"] = r["cumple_calidad"] and r["cumple_velocidad"] and r["cumple_recursos"]

guardar_json({"equipo": equipo(), "versiones": {"tensorflow": tf.__version__, "keras": keras.__version__,
              "onnxruntime": ort.__version__, "tf2onnx": tf2onnx.__version__},
              "tam_base_tflite_kb": TAM_BASE, "acc_base": acc_base, "n_test": int(len(y_test)),
              "variantes": filas}, "variantes.json")
print(json.dumps(equipo(), ensure_ascii=False))
