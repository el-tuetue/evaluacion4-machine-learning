"""Paso 1: arma el dataset de 1.230 comentarios descrito en el informe de la Evaluación 3:
los 1.200 del generador (semilla 42) + los 30 comentarios propios de la dupla (10 por clase)."""
import os

import pandas as pd

from comun import DATOS

base = pd.read_csv(os.path.join(DATOS, "comentarios_productos.csv"))
propios = pd.read_csv(os.path.join(DATOS, "comentarios_propios.csv"))
assert len(base) == 1200 and len(propios) == 30
assert propios["sentimiento"].value_counts().eq(10).all()
assert not set(propios["comentario"]) & set(base["comentario"])

df = pd.concat([base, propios], ignore_index=True).sample(frac=1, random_state=42)
df.to_csv(os.path.join(DATOS, "comentarios_productos_1230.csv"), index=False, encoding="utf-8")
print(len(df), df["sentimiento"].value_counts().to_dict())
