"""Paso 4: copia la variante elegida al servicio, verifica que el vectorizado sin TensorFlow
es idéntico a TextVectorization y genera los datos fijos que usan las pruebas de CI."""
import json
import os
import shutil
import sys

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import numpy as np

from comun import CLASES, DATOS, MODELOS, RAIZ, crear_vectorizador, guardar_json

SERV = os.path.join(RAIZ, "servicio")
os.makedirs(os.path.join(SERV, "tests"), exist_ok=True)
shutil.copy(os.path.join(MODELOS, "modelo_int8.onnx"), os.path.join(SERV, "modelo.onnx"))
shutil.copy(os.path.join(MODELOS, "vocabulario.json"), os.path.join(SERV, "vocabulario.json"))
sys.path.insert(0, SERV)
import app as servicio  # noqa: E402

d = np.load(os.path.join(DATOS, "split_vectorizado.npz"), allow_pickle=True)
Xtr_txt, Xte_txt, Xte, yte = d["X_train_texto"], d["X_test_texto"], d["X_test"], d["y_test"]

# Vectorizador de referencia (Keras) reconstruido igual que en el entrenamiento
v = crear_vectorizador(Xtr_txt)
assert v.get_vocabulary() == servicio.VOCAB, "el vocabulario guardado no coincide"

ESPECIALES = [
    "¡Excelente! ¿Llegó rápido? Sí, ¡llegó súper rápido!",
    "PÉSIMO... no funcionó; nunca más (de verdad).",
    "El niño quedó feliz: la cámara es increíble, 100% recomendada.",
    "Cumple — nada más… ni menos",
    "precio-calidad «insuperable» y el envío “rápido”",
    "Ñandú pingüino acción ÁRBOL camión",
    "  espacios    múltiples\ty\ttabulaciones\n",
    "palabra " * 30,
    "@#$% &*() !!!",
    "Llegó roto 😡 y nadie responde",
]
textos = list(Xte_txt) + ESPECIALES
ref = np.asarray(v(np.array(textos)))
nuestro = np.vstack([servicio.vectorizar(t) for t in textos])
dif = [t for t, a, b in zip(textos, ref, nuestro) if not np.array_equal(a, b)]
print(f"Vectorizado: {len(textos) - len(dif)}/{len(textos)} idénticos")
for t in dif:
    print("  DIFERENTE:", repr(t))
assert np.array_equal(ref[: len(Xte)], Xte)

# Datos fijos para el CI (sin TensorFlow): vectores esperados y subconjunto de X_test
with open(os.path.join(SERV, "tests", "vectores_esperados.json"), "w", encoding="utf-8") as f:
    json.dump([{"texto": t, "ids": r.tolist()} for t, r in zip(textos, ref)], f, ensure_ascii=False)
rng = np.random.default_rng(42)
idx = np.concatenate([rng.choice(np.where(yte == k)[0], 20, replace=False) for k in range(3)])
with open(os.path.join(SERV, "tests", "subconjunto_test.json"), "w", encoding="utf-8") as f:
    json.dump([{"texto": str(Xte_txt[i]), "clase": CLASES[int(yte[i])]} for i in sorted(idx)],
              f, ensure_ascii=False, indent=1)

# Prueba con los 10 comentarios propios de la Evaluación 3 (no están en el dataset)
from fastapi.testclient import TestClient  # noqa: E402

PROPIOS = [
    ("Genial, se rompió al tercer día. Servicio al cliente: brillante por su ausencia.", "malo"),
    ("No está mal, aunque el material se siente plástico y endeble.", "neutro"),
    ("La uso a diario y anda perfecto, la recomiendo sin miedo.", "bueno"),
    ("Ni fu ni fa, cumple pero no volvería a comprarla.", "neutro"),
    ("Pésimo, llegó con la pantalla rayada y nadie responde.", "malo"),
    ("Ojo, el teclado es una joya: silencioso, firme y llegó al toque.", "bueno"),
    ("Excelente, se apaga solo cada 20 minutos. Una maravilla para trabajar.", "malo"),
    ("Está bien, ni fu ni fa. Cumple pero no emociona.", "neutro"),
    ("No esperaba mucho por el precio, pero el monitor me dejó sorprendido.", "bueno"),
    ("El producto llegó bien, aunque la caja venía medio golpeada.", "neutro"),
]
cli = TestClient(servicio.app)
salida = []
for t, esperado in PROPIOS:
    r = cli.post("/clasificar", json={"texto": t}).json()
    salida.append({"texto": t, "esperado": esperado, **r})
    print(f"{r['clase']:7s} (esperado {esperado:7s}) {r['probabilidades']}  {t}")
vacio = cli.post("/clasificar", json={"texto": ""})
espacios = cli.post("/clasificar", json={"texto": "   "})
print("vacío ->", vacio.status_code, "| solo espacios ->", espacios.status_code)
guardar_json({"vectorizado_identicos": len(textos) - len(dif), "vectorizado_total": len(textos),
              "especiales": ESPECIALES, "diferentes": dif, "comentarios_propios": salida,
              "salud": cli.get("/salud").json(),
              "vacio": {"status": vacio.status_code, "detalle": vacio.json()},
              "espacios": {"status": espacios.status_code}}, "servicio.json")
