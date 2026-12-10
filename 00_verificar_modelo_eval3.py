"""Paso 0: reconstruye el vectorizador de la Evaluación 3 (no se guardó) y verifica
que el modelo .keras entregado reproduce el accuracy informado sobre X_test."""
import os
import sys

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import keras
import numpy as np

from comun import DATOS, cargar_split, crear_vectorizador

csv = sys.argv[1] if len(sys.argv) > 1 else "comentarios_productos.csv"
keras.utils.set_random_seed(42)
Xtr, Xte, ytr, yte = cargar_split(csv)
v = crear_vectorizador(Xtr)
modelo = keras.models.load_model(os.path.join(DATOS, "modelo_resenas_unidad3.keras"))
pred = modelo.predict(v(Xte), verbose=0).argmax(1)
print(f"CSV={csv} filas_test={len(yte)} vocab={len(v.get_vocabulary())}")
print(f"accuracy .keras entregado sobre X_test: {np.mean(pred == yte):.4f}")
