"""Utilidades compartidas: carga del dataset, split y vectorizado idénticos a la Evaluación 3."""
import json
import os

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

RAIZ = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(RAIZ, "datos")
MODELOS = os.path.join(RAIZ, "modelos")
RESULTADOS = os.path.join(RAIZ, "resultados")
os.makedirs(MODELOS, exist_ok=True)
os.makedirs(RESULTADOS, exist_ok=True)

# Mismo mapeo que el notebook de la Evaluación 3: el índice de salida del modelo
# corresponde a esta posición. NO usar ['bueno', 'malo', 'neutro'].
MAPA = {"malo": 0, "bueno": 1, "neutro": 2}
CLASES = ["malo", "bueno", "neutro"]
LARGO = 20
MAX_TOKENS = 2000


def cargar_split(csv="comentarios_productos_1230.csv"):
    df = pd.read_csv(os.path.join(DATOS, csv))
    df["sentimiento_num"] = df["sentimiento"].map(MAPA)
    return train_test_split(
        df["comentario"].astype(str).values,
        df["sentimiento_num"].values,
        test_size=0.15,
        stratify=df["sentimiento_num"].values,
        random_state=42,
    )


def crear_vectorizador(textos_train):
    from keras import layers

    v = layers.TextVectorization(
        max_tokens=MAX_TOKENS, output_mode="int", output_sequence_length=LARGO
    )
    v.adapt(textos_train)
    return v


def guardar_json(obj, nombre):
    with open(os.path.join(RESULTADOS, nombre), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def equipo():
    import platform
    import subprocess

    cpu = platform.processor()
    try:
        cpu = subprocess.run(
            ["powershell", "-NoProfile", "-c", "(Get-CimInstance Win32_Processor).Name"],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip() or cpu
        ram = subprocess.run(
            ["powershell", "-NoProfile", "-c",
             "[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)"],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()
    except Exception:
        ram = "?"
    return {"cpu": cpu, "ram_gb": ram, "so": f"{platform.system()} {platform.release()} ({platform.version()})",
            "python": platform.python_version()}


def medir_latencia(fn, x, n=300, warmup=30):
    """Latencia por comentario en ms: un comentario por invocación, con calentamiento."""
    import time

    for i in range(warmup):
        fn(x[i % len(x)][None, :])
    t = []
    for i in range(n):
        xi = x[i % len(x)][None, :]
        t0 = time.perf_counter()
        fn(xi)
        t.append((time.perf_counter() - t0) * 1000)
    return float(np.mean(t)), float(np.percentile(t, 95))
