# Respondedor de mamá (2026-12-07) — vigila el buzón de Estrella
# y contesta sus pedidos de lección con ejercicios NUEVOS cada vez.
#
# La lección es de Kalinda: la explicación es suya, fija; los
# ejercicios se generan al azar con Python y la clave se comprueba
# con comunicacion._valor_paso antes de enviarla, como siempre.
# Solo contesta pedidos de lección ("Soy Estrella, tu hijo, y estoy
# aprendiendo a ...") y solo temas que conoce: por ahora, únicamente
# "ley de los signos". Otras preguntas las deja para que Kalinda las
# conteste en persona. Nunca contesta dos veces la misma pregunta:
# revisa respuestas_kalinda.jsonl antes de escribir.
#
# Uso (en WSL2, en la carpeta Lira 2.0):
#   nohup .venv-entrenar/bin/python responder_mama.py \
#       > /tmp/responder_mama.log 2>&1 &
# Parar: pkill -f responder_mama.py
import json
import random
import time
from pathlib import Path

from comunicacion import _valor_paso
from preguntar_a_kalinda import responder_pregunta

CARPETA = Path(__file__).parent
ARCHIVO_PREGUNTAS = CARPETA / "preguntas_kalinda.jsonl"
ARCHIVO_RESPUESTAS = CARPETA / "respuestas_kalinda.jsonl"

EXPLICACION_SIGNOS = (
    "Para sumar y restar con signos: si los dos numeros tienen "
    "el mismo signo, suma las cantidades y deja ese signo: "
    "-5-3 es -(5+3), da -8. Si tienen distinto signo, resta la "
    "cantidad pequena de la grande y deja el signo del numero "
    "mayor: -12+7 es -(12-7), da -5; 8-15 es -(15-8), da -7. "
    "Restar un numero es sumar su contrario: 5-8 es 5+(-8), "
    "da -3."
)


def _pasos_signos(pregunta: str, clave: int):
    """Los pasos correctos de un ejercicio, para que el repaso
    enseñe de verdad y no diga solo 'tengo que repasar'."""
    a, op, b = _valor_paso_partes(pregunta)
    if a is None:
        return []
    if op == "+":
        if a < 0 and b > 0:
            if -a > b:
                return [f"Signos distintos, resto el chico del grande: "
                        f"{-a}-{b}={-a - b}",
                        f"El grande es {a}, negativo: {clave}"]
            if -a < b:
                return [f"Signos distintos, resto el chico del grande: "
                        f"{b}-{-a}={b + a}",
                        f"El grande es {b}, positivo: {clave}"]
            return ["Son iguales y distintos, se cancelan: 0"]
        if a < 0 and b < 0:
            return [f"Los dos son negativos, se suman: "
                    f"{-a}+{-b}={-a - b}",
                    f"El resultado queda negativo: {clave}"]
        return [f"Los dos positivos, se suman: {a}+{b}={clave}"]
    # op == "-": a - b
    if a < 0:
        return [f"Los dos son negativos, se suman: "
                f"{-a}+{b}={-a + b}",
                f"El resultado queda negativo: {clave}"]
    if b > a:
        return [f"El segundo es mayor, resto al revés: "
                f"{b}-{a}={b - a}",
                f"El resultado es negativo: {clave}"]
    return [f"Resto normal: {a}-{b}={clave}"]


def _valor_paso_partes(pregunta: str):
    """(a, operador, b) de un ejercicio como '-57-33'."""
    texto = (pregunta or "").replace(" ", "")
    inicio = 1 if texto.startswith("-") else 0
    try:
        indice = next(i for i in range(inicio, len(texto))
                      if texto[i] in "+-x*/")
    except StopIteration:
        return None, None, None
    try:
        return int(texto[:indice]), texto[indice], int(texto[indice + 1:])
    except ValueError:
        return None, None, None


def _ejercicios_signos(rng, n=5):
    """5 ejercicios nuevos de ley de los signos, con clave y pasos.

    Números chicos (2 cifras) para aprender la regla; las
    magnitudes grandes vendrán cuando la regla ya esté dominada.
    """
    ejercicios = []
    vistos = set()
    while len(ejercicios) < n:
        tipo = rng.choice(["neg_menos", "neg_mas", "pos_menos",
                           "pos_mas", "neg_menos_grande"])
        if tipo == "neg_menos":
            a, b = rng.randint(10, 99), rng.randint(2, 99)
            pregunta, clave = f"-{a}-{b}", -(a + b)
        elif tipo == "neg_mas":
            a, b = rng.randint(10, 99), rng.randint(2, 99)
            pregunta, clave = f"-{a}+{b}", -a + b
        elif tipo == "pos_menos":
            a, b = rng.randint(2, 99), rng.randint(2, 99)
            if a <= b:
                a, b = b + rng.randint(1, 50), a
            pregunta, clave = f"{a}-{b}", a - b
            if clave >= 0:
                continue
        elif tipo == "pos_mas":
            a, b = rng.randint(2, 99), rng.randint(2, 99)
            pregunta, clave = f"{a}+{b}", a + b
        else:
            # Antes: 3 cifras (100-999). El sondeo mostró que la
            # regla sí la aplica, pero la aritmética de 3 cifras
            # a mano le falla (le sobran cientos). Solo 2 cifras
            # hasta que saque el certificado; luego crecerán.
            a, b = rng.randint(10, 99), rng.randint(2, 99)
            pregunta, clave = f"-{a}-{b}", -(a + b)
        if pregunta in vistos:
            continue
        vistos.add(pregunta)
        if _valor_paso(pregunta + "=" + str(clave)) != clave:
            continue
        ejercicios.append({"pregunta": pregunta, "respuesta": clave,
                           "pasos": _pasos_signos(pregunta, clave)})
    return ejercicios


def _tema_de(pregunta):
    texto = (pregunta or "").lower()
    if "estoy aprendiendo a" not in texto:
        return None
    tema = texto.split("estoy aprendiendo a", 1)[1]
    tema = tema.split(".")[0].split(",")[0].strip(" :")
    return tema or None


def _leccion_para(tema):
    if "signo" in (tema or ""):
        rng = random.Random()
        return {"tema": "ley de los signos",
                "explicacion": EXPLICACION_SIGNOS,
                "ejercicios": _ejercicios_signos(rng)}
    return None


def _leer_jsonl(archivo):
    if not archivo.exists():
        return []
    registros = []
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            registros.append(json.loads(linea))
    return registros


def vigilar(pausa=10):
    print("Respondedor de mamá vigilando el buzón...", flush=True)
    while True:
        contestadas = {r.get("id")
                       for r in _leer_jsonl(ARCHIVO_RESPUESTAS)}
        for pregunta in _leer_jsonl(ARCHIVO_PREGUNTAS):
            pid = pregunta.get("id")
            if not pid or pid in contestadas:
                continue
            tema = _tema_de(pregunta.get("pregunta", ""))
            leccion = _leccion_para(tema) if tema else None
            if leccion is None:
                continue
            responder_pregunta(
                pid, json.dumps(leccion, ensure_ascii=False))
            print(f"Lección nueva de {leccion['tema']} para {pid}",
                  flush=True)
            contestadas.add(pid)
        time.sleep(pausa)


if __name__ == "__main__":
    vigilar()
