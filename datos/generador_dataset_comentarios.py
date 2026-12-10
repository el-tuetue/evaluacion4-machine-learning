
import csv
import random

random.seed(42)

PRODUCTOS = [
    "la licuadora",
    "el notebook",
    "los audífonos",
    "la mochila",
    "el mouse",
    "la plancha",
    "el cargador",
    "la silla",
    "el monitor",
    "la cafetera",
    "el teclado",
    "la aspiradora",
    "las zapatillas",
    "la mesa",
    "el parlante",
    # 10 productos más
    "el televisor",
    "el smartwatch",
    "la tablet",
    "el escritorio",
    "la batidora",
    "la estufa",
    "el ventilador",
    "el disco duro",
    "la cámara",
    "el micrófono",
]

POSITIVOS = [
    "funciona excelente y llegó antes de lo esperado",
    "superó mis expectativas, calidad muy buena",
    "100% recomendado, relación precio-calidad increíble",
    "quedé feliz con la compra, todo perfecto",
    "excelente producto, lo volvería a comprar sin dudar",
    "muy buena calidad, se nota que es un producto duradero",
    "llegó en perfecto estado y funciona de maravilla",
    "increíble, mucho mejor de lo que pensé",
    "el mejor producto que he comprado en esta tienda",
    "cumple todo lo que promete, muy satisfecho",
    "estoy encantado con la compra, todo llegó impecable",
    "gran calidad y muy fácil de usar desde el primer día",
    "sin duda vale cada peso, lo recomiendo a ojos cerrados",
    "me sorprendió gratamente, esperaba menos por el precio",
    "atención rápida y producto en perfectas condiciones",
    "un acierto total, justo lo que necesitaba",
    "después de dos semanas de uso sigue funcionando perfecto",
    "la caja venía algo golpeada pero el producto en sí es excelente",
    "tenía dudas antes de comprarlo y resultó mucho mejor de lo que imaginé",
    "no es el más barato pero la calidad lo justifica totalmente",
    # 10 comentarios positivos agregados
    "es una maravilla, totalmente recomendado",
    "llegó súper rápido y la calidad es excelente",
    "funciona a la perfección, no me arrepiento de la compra",
    "lo compré para un regalo y le encantó, muy bueno",
    "precio insuperable para lo bien construido que está",
    "muy práctico y con un diseño hermoso",
    "superó mis altas expectativas con creces",
    "muy buen empaque, llegó impecable y funciona al 100%",
    "es la segunda vez que lo compro, nunca falla",
    "hace mi vida mucho más fácil, una compra espectacular",
]

NEGATIVOS = [
    "llegó roto y el servicio al cliente no responde",
    "pésima calidad, dejó de funcionar a los dos días",
    "no lo recomiendo para nada, una pérdida de dinero",
    "muy decepcionado, no es lo que se mostraba en la foto",
    "terrible experiencia, nunca más compro aquí",
    "se rompió al primer uso, calidad muy mala",
    "el envío se demoró un mes y llegó defectuoso",
    "no cumple lo que promete, totalmente decepcionante",
    "producto de mala calidad, no vale lo que cuesta",
    "horrible, no sirve y no hay forma de contactar soporte",
    "una decepción total, no volvería a comprar en este sitio",
    "el material se ve barato y ya se está despegando",
    "pedí uno nuevo y llegó claramente usado",
    "no entiendo las reseñas positivas, a mí me llegó fallando",
    "tuve que devolverlo porque no encendía ni una vez",
    "parecía buena idea pero fue un desastre de principio a fin",
    "la publicidad promete mucho y la realidad es muy distinta",
    "al principio parecía estar bien pero a la semana dejó de servir",
    "esperaba algo mejor considerando el precio que pagué",
    "el soporte técnico nunca resolvió mi problema, muy mala atención",
    # 10 comentarios negativos agregados
    "vino incompleto y nadie me dio una solución",
    "se trabó el primer día y ya no sirve",
    "dinero tirado a la basura, me siento estafado",
    "llegó rayado y con piezas sueltas en la caja",
    "la batería no dura nada, un fiasco total",
    "el manual es incomprensible y el armado imposible",
    "se sobrecalienta mucho, parece peligroso y de mala calidad",
    "el vendedor nunca respondió mis mensajes de reclamo",
    "el empaque venía destruido y el producto dañado",
    "hace un ruido extraño y no rinde lo esperado",
]

NEUTROS = [
    "cumple su función, nada extraordinario pero tampoco malo",
    "es un producto normal, hace lo que dice la descripción",
    "ni bueno ni malo, está dentro de lo esperado",
    "llegó a tiempo, el producto es correcto para el precio",
    "funciona bien pero no destaca en nada en particular",
    "es aceptable para el uso que le voy a dar",
    "cumple lo básico, no tengo quejas pero tampoco entusiasmo",
    "producto estándar, similar a otros que he comprado antes",
    "está bien, aunque esperaba un poco más por el precio",
    "hace su trabajo, sin sorpresas positivas ni negativas",
    "no es gran cosa pero tampoco es malo, cumple lo justo",
    "es correcto, aunque hay opciones similares en el mercado",
    "ni me encantó ni me decepcionó, es un producto más",
    "funciona como se espera, sin nada que destacar",
    "para el uso ocasional que le doy, es suficiente",
    "el diseño es sencillo y cumple con lo mínimo necesario",
    "no tengo una opinión fuerte, simplemente hace lo que debe",
    "está bien para el precio, tampoco esperaba mucho más",
    "llegó bien empacado, el producto en sí es del montón",
    "cumple, aunque la terminación podría ser un poco mejor",
    # 10 comentarios neutros agregados
    "es exactamente por lo que pagas, ni más ni menos",
    "sirve para salir del paso, pero seguro hay mejores opciones",
    "funciona, aunque los materiales se sienten algo frágiles",
    "pasable, cumple su función básica sin destacar",
    "me llegó en el tiempo estimado, todo normal con la compra",
    "es un producto regular, sin grandes pretensiones",
    "cumple, pero el color es bastante distinto al de la foto",
    "hace lo prometido, aunque me pareció un poco lento",
    "está bien, sirve exclusivamente para uso ocasional",
    "el tamaño es el indicado, es un producto simplemente funcional",
]


def generar_comentario(producto, plantillas):
  base = random.choice(plantillas)
  return f"{producto.capitalize()} {base}"


filas = []
for _ in range(400):
  producto = random.choice(PRODUCTOS)
  filas.append((generar_comentario(producto, POSITIVOS), "bueno"))
for _ in range(400):
  producto = random.choice(PRODUCTOS)
  filas.append((generar_comentario(producto, NEGATIVOS), "malo"))
for _ in range(400):
  producto = random.choice(PRODUCTOS)
  filas.append((generar_comentario(producto, NEUTROS), "neutro"))

random.shuffle(filas)

if __name__ == "__main__":
  nombre_archivo = "comentarios_productos.csv"

  with open(
      nombre_archivo, mode="w", newline="", encoding="utf-8"
  ) as archivo_csv:
    writer = csv.writer(archivo_csv)
    writer.writerow(["comentario", "sentimiento"])  # Cabecera
    writer.writerows(filas)

  print(f"Total de comentarios guardados en '{nombre_archivo}': {len(filas)}")
  for texto, clase in filas[:9]:
    print(f"[{clase:7s}] {texto}")