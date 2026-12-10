"""Paso 5: memoria RAM del proceso y tamaño de las dependencias de cada runtime candidato
(argumento: 'onnx' o 'tflite'). Se ejecuta en procesos separados para no mezclar mediciones."""
import os
import sys

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import psutil

proc = psutil.Process()
antes = proc.memory_info().rss / 2**20
x = None
if sys.argv[1] == "onnx":
    sys.path.insert(0, "servicio")
    import app
    for _ in range(50):
        app.SESION.run(None, {app.ENTRADA: app.vectorizar("llegó roto y nadie responde")})
else:
    import numpy as np
    import tensorflow as tf
    it = tf.lite.Interpreter(model_path="modelos/base_dr.tflite", num_threads=1)
    it.allocate_tensors()
    for _ in range(50):
        it.set_tensor(it.get_input_details()[0]["index"], np.zeros((1, 20), np.int32)); it.invoke()
print(f"{sys.argv[1]} RSS_MB={proc.memory_info().rss / 2**20:.1f} (python vacío {antes:.1f})")
