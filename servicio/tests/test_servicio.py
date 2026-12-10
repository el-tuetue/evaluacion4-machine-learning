"""Pruebas automáticas del servicio (se ejecutan en cada push con GitHub Actions).

Umbrales (justificación en el informe):
- ACC_MIN = 0.97: el modelo base tiene 99,46 % en X_test y el criterio de aceptación permite
  perder hasta 2 pp (97,46 %); sobre 60 casos fijos, 0,97 tolera como máximo 1 error.
- LAT_P95_MAX_MS = 20: criterio de aceptación de la evaluación (p95 por comentario, 1 hilo),
  medido aquí extremo a extremo (HTTP + vectorizado + modelo), así que es más exigente.
- TAM_MAX_KB = 82: 50 % del TFLite float32 sin optimizar de la línea base (163,7 KB).
"""
import json
import os
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import RUTA_MODELO, app, vectorizar

ACC_MIN, LAT_P95_MAX_MS, TAM_MAX_KB = 0.97, 20.0, 82.0
AQUI = os.path.dirname(os.path.abspath(__file__))
cliente = TestClient(app)


def cargar(nombre):
    with open(os.path.join(AQUI, nombre), encoding="utf-8") as f:
        return json.load(f)


def pedir(texto):
    return cliente.post("/clasificar", json={"texto": texto})


def test_salud():
    r = cliente.get("/salud")
    assert r.status_code == 200 and r.json()["estado"] == "ok"


def test_formato_respuesta():
    r = pedir("excelente producto, llegó rápido")
    assert r.status_code == 200
    cuerpo = r.json()
    assert set(cuerpo) == {"clase", "probabilidades"}
    assert cuerpo["clase"] in ("bueno", "malo", "neutro")
    assert set(cuerpo["probabilidades"]) == {"bueno", "malo", "neutro"}
    assert abs(sum(cuerpo["probabilidades"].values()) - 1) < 1e-2
    assert cuerpo["clase"] == max(cuerpo["probabilidades"], key=cuerpo["probabilidades"].get)


@pytest.mark.parametrize("cuerpo", [{"texto": ""}, {"texto": "   "}, {}, {"texto": "x" * 1001}])
def test_entradas_invalidas_son_rechazadas(cuerpo):
    assert cliente.post("/clasificar", json=cuerpo).status_code == 422


@pytest.mark.parametrize("caso", cargar("vectores_esperados.json"), ids=lambda c: c["texto"][:30])
def test_vectorizado_igual_a_textvectorization(caso):
    assert vectorizar(caso["texto"])[0].tolist() == caso["ids"]


def test_accuracy_minima():
    casos = cargar("subconjunto_test.json")  # 60 comentarios fijos de X_test (20 por clase)
    aciertos = [pedir(c["texto"]).json()["clase"] == c["clase"] for c in casos]
    acc = float(np.mean(aciertos))
    print(f"accuracy subconjunto X_test: {acc:.4f}")
    assert acc >= ACC_MIN


def test_latencia_p95():
    for _ in range(20):  # calentamiento
        pedir("producto regular")
    t = []
    for _ in range(200):
        t0 = time.perf_counter()
        pedir("cumple lo básico, aunque la caja llegó golpeada")
        t.append((time.perf_counter() - t0) * 1000)
    p95 = float(np.percentile(t, 95))
    print(f"latencia p95 extremo a extremo: {p95:.2f} ms")
    assert p95 <= LAT_P95_MAX_MS


def test_tamano_modelo():
    assert os.path.getsize(RUTA_MODELO) / 1024 <= TAM_MAX_KB
