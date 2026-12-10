"""Paso 2: reproduce el entrenamiento de la Evaluación 3 sobre el dataset de 1.230 comentarios,
con exactamente la misma arquitectura, semilla, split e hiperparámetros del notebook
evaluacion3ML.ipynb. Esta vez se guardan también el vocabulario y los conjuntos vectorizados."""
import json
import os

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import keras
import numpy as np
from keras import layers, models

from comun import DATOS, MODELOS, cargar_split, crear_vectorizador, guardar_json

keras.utils.set_random_seed(42)
Xtr_txt, Xte_txt, ytr, yte = cargar_split()
v = crear_vectorizador(Xtr_txt)
Xtr = np.asarray(v(Xtr_txt), dtype=np.int32)
Xte = np.asarray(v(Xte_txt), dtype=np.int32)

modelo = models.Sequential([
    layers.Input(shape=(20,)),
    layers.Embedding(input_dim=2000, output_dim=16, mask_zero=True),
    layers.LSTM(32, dropout=0.2),
    layers.Dense(16, activation="relu"),
    layers.Dense(3, activation="softmax"),
])
modelo.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
modelo.fit(Xtr, ytr, epochs=10, batch_size=32, validation_split=0.15, verbose=2)
_, acc = modelo.evaluate(Xte, yte, verbose=0)
print(f"Parámetros: {modelo.count_params()}  accuracy X_test: {acc:.4f}")

modelo.save(os.path.join(MODELOS, "modelo_base.keras"))
with open(os.path.join(MODELOS, "vocabulario.json"), "w", encoding="utf-8") as f:
    json.dump(v.get_vocabulary(), f, ensure_ascii=False)
np.savez(os.path.join(DATOS, "split_vectorizado.npz"), X_train=Xtr, y_train=ytr, X_test=Xte, y_test=yte,
         X_test_texto=Xte_txt, X_train_texto=Xtr_txt)
guardar_json({"parametros": int(modelo.count_params()), "accuracy_test": float(acc),
              "n_train": int(len(ytr)), "n_test": int(len(yte)),
              "vocabulario": len(v.get_vocabulary())}, "entrenamiento_base.json")
