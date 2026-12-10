"""Servicio de clasificación de comentarios (bueno / malo / neutro).

Ejecutar:  uvicorn app:app --host 0.0.0.0 --port 8000   (desde la carpeta servicio/)
Depende solo de FastAPI, NumPy y ONNX Runtime: no necesita TensorFlow.
"""
import json
import os
import re

import numpy as np
import onnxruntime as ort
from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA_MODELO = os.environ.get("MODELO_ONNX", os.path.join(AQUI, "modelo.onnx"))
RUTA_VOCAB = os.path.join(AQUI, "vocabulario.json")

# Mismo orden que el entrenamiento (Evaluación 3): malo=0, bueno=1, neutro=2.
CLASES = ["malo", "bueno", "neutro"]
LARGO = 20

with open(RUTA_VOCAB, encoding="utf-8") as f:
    VOCAB = json.load(f)  # salida de TextVectorization.get_vocabulary()
INDICE = {palabra: i for i, palabra in enumerate(VOCAB)}  # '' = 0 (relleno), '[UNK]' = 1
# Mismos caracteres que elimina el estándar 'lower_and_strip_punctuation' de Keras
# (solo puntuación ASCII: '¡', '¿' y '…' NO se eliminan, igual que en el entrenamiento).
PUNT = re.compile(r"[!\"#$%&()\*\+,\-\./:;<=>?@\[\\\]^_`{|}~']")


def vectorizar(texto: str) -> np.ndarray:
    """Replica TextVectorization(max_tokens=2000, output_sequence_length=20) sin TensorFlow."""
    palabras = PUNT.sub("", texto.lower()).split()
    ids = [INDICE.get(p, 1) for p in palabras][:LARGO]
    return np.array([ids + [0] * (LARGO - len(ids))], dtype=np.int32)


opciones = ort.SessionOptions()
opciones.intra_op_num_threads = 1  # el servidor tiene 1 vCPU compartida
opciones.inter_op_num_threads = 1
SESION = ort.InferenceSession(RUTA_MODELO, opciones, providers=["CPUExecutionProvider"])
ENTRADA = SESION.get_inputs()[0].name

app = FastAPI(title="Clasificador de comentarios", version="1.0.0")


class Comentario(BaseModel):
    texto: str = Field(min_length=1, max_length=1000, description="Comentario del cliente")

    @field_validator("texto")
    @classmethod
    def no_solo_espacios(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("el comentario no puede estar vacío ni tener solo espacios")
        return v


@app.get("/salud")
def salud():
    return {"estado": "ok", "modelo": os.path.basename(RUTA_MODELO)}


@app.post("/clasificar")
def clasificar(c: Comentario):
    p = SESION.run(None, {ENTRADA: vectorizar(c.texto)})[0][0]
    return {
        "clase": CLASES[int(p.argmax())],
        "probabilidades": {k: round(float(v), 4) for k, v in zip(CLASES, p)},
    }
