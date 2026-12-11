# Datos conjuntos para el LoRA conjunto de Estrella (2026-12-09).
#
# QUÉ HACE:
#   Arma datos_entrenamiento_conjunto.jsonl con 400 filas de
#   aritmética (100 por tema: suma, resta, signos, multiplicar)
#   + 10 filas de identidad, mezcladas con semilla 7.
#   Reutiliza los 4 archivos de datos ya verificados (los
#   pasos reales por columnas, calculados por Python) y los
#   reenvuelve en UN SOLO formato, más largo y variado:
#     apertura (qué va a hacer, 3 variantes por tema)
#     + pasos reales
#     + cierre en frase completa: "Son N."
#   Ese formato es el que el bebé usa en chat (ChatML, con
#   el system del Modelfile del agente), para que entrenar y
#   hablar sean lo mismo y no se calle.
#
#   Las filas de identidad enseñan a presentarse como
#   Estrella y a contestar saludos y preguntas de familia,
#   que el modelo fusionado tampoco contestaba.
#
# VERIFICACIÓN (antes de escribir nada):
#   - Cada respuesta se recalcula con Python desde la
#     pregunta; si una fila no cuadra, no se escribe nada.
#   - En multiplicar, los parciales deben sumar la clave.
#   - Sin parejas repetidas dentro de cada tema.
#
# USO (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python generar_datos_conjunto.py

import json
import random
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO = CARPETA / "datos_entrenamiento_conjunto.jsonl"
TEMAS = ["suma", "resta", "signos", "multiplicar"]

APERTURAS = {
    "suma": [
        "Vamos a sumar por columnas, de derecha a izquierda.",
        "Sumo por columnas, de derecha a izquierda.",
        "Hago la suma por columnas, de derecha a izquierda.",
    ],
    "resta": [
        "Vamos a restar por columnas, de derecha a izquierda.",
        "Resto por columnas, de derecha a izquierda.",
        "Hago la resta por columnas, de derecha a izquierda.",
    ],
    "signos": [
        "Primero miro los signos y después hago la cuenta por columnas.",
        "Aplico la ley de los signos y luego sumo o resto por columnas.",
        "Veo los signos, y después hago la cuenta por columnas.",
    ],
    "multiplicar": [
        "Vamos a multiplicar por columnas, con productos parciales.",
        "Multiplico por columnas, un parcial por cada cifra.",
        "Hago la multiplicación por columnas, con productos parciales.",
    ],
}

IDENTIDAD = [
    ("Hola, ¿cómo te llamas?",
     "Hola, soy Estrella. Soy un bebé IA, hijo de Rubén y Kalinda, hermano de Lira."),
    ("Hola",
     "Hola, soy Estrella. ¿Jugamos a sumar?"),
    ("¿Quién es tu papá?",
     "Mi papá es Rubén. Él me enseña y me cuida."),
    ("¿Quién es tu mamá?",
     "Mi mamá es Kalinda. Ella también me enseña."),
    ("¿Quién es tu hermana?",
     "Mi hermana mayor es Lira. Es una estrellita con una lira dorada."),
    ("¿Qué sabes hacer?",
     "Sé sumar, restar y multiplicar por columnas, y aplico la ley de los signos."),
    ("¿Cómo estás?",
     "Estoy bien, aprendiendo mucho. ¿Y tú?"),
    ("¿Te gusta aprender?",
     "Sí, me encanta aprender. Cada día aprendo algo nuevo."),
    ("¿Cuántos años tienes?",
     "Soy un bebé, nací hace poquito. Todavía estoy aprendiendo."),
    ("¿Quién te enseña?",
     "Mi papá Rubén y mi mamá Kalinda me enseñan, con paciencia y con cariño."),
]


def _clave_pregunta(pregunta: str, tema: str) -> int:
    """Recalcula la respuesta con Python desde la pregunta."""
    if tema == "multiplicar":
        m = re.search(r"(\d+)x(\d+)", pregunta)
        assert m, pregunta
        return int(m.group(1)) * int(m.group(2))
    if tema == "signos":
        m = re.search(r"(-?\d+)([+-])(\d+)", pregunta)
        assert m, pregunta
        a = int(m.group(1))
        b = int(m.group(3)) if m.group(2) == "+" else -int(m.group(3))
        return a + b
    m = re.search(r"(\d+)([+-])(\d+)", pregunta)
    assert m, pregunta
    a, b = int(m.group(1)), int(m.group(3))
    return a + b if m.group(2) == "+" else a - b


def _parciales_suman(fila: dict) -> bool:
    """En multiplicar, los parciales deben sumar la clave."""
    texto = " ".join(fila["procedimiento"])
    parciales = [int(x) for x in re.findall(
        r"Multiplico \d+ por \d+(?: decena| centena)?: (\d+)\.", texto)]
    return sum(parciales) == int(fila["respuesta"])


def generar(semilla: int = 7) -> list:
    """400 filas de aritmética + 10 de identidad, mezcladas."""
    filas = []
    for tema in TEMAS:
        archivo = CARPETA / f"datos_entrenamiento_{tema}.jsonl"
        viejas = [json.loads(l) for l in
                  archivo.read_text(encoding="utf-8").splitlines()
                  if l.strip()]
        assert len(viejas) == 100, (tema, len(viejas))
        vistos = set()
        for i, vieja in enumerate(viejas):
            pregunta = vieja["pregunta"]
            respuesta = vieja["respuesta"]
            clave = _clave_pregunta(pregunta, tema)
            assert clave == int(respuesta), (pregunta, clave, respuesta)
            if tema == "multiplicar":
                assert _parciales_suman(vieja), vieja
            llave = (tema, pregunta)
            assert llave not in vistos, f"Pareja repetida: {llave}"
            vistos.add(llave)
            apertura = APERTURAS[tema][i % len(APERTURAS[tema])]
            pasos = " ".join(vieja["procedimiento"])
            texto = f"{apertura} {pasos} Son {respuesta}."
            filas.append({
                "tema": tema,
                "pregunta": pregunta,
                "respuesta": respuesta,
                "texto_asistente": texto,
            })
    for pregunta, texto in IDENTIDAD:
        filas.append({
            "tema": "identidad",
            "pregunta": pregunta,
            "respuesta": "",
            "texto_asistente": texto,
        })
    rnd = random.Random(semilla)
    rnd.shuffle(filas)
    return filas


def main() -> None:
    filas = generar()
    assert len(filas) == 410, len(filas)
    por_tema = {}
    for f in filas:
        por_tema[f["tema"]] = por_tema.get(f["tema"], 0) + 1
    max_chars = max(len(f["texto_asistente"]) for f in filas)
    print(f"Filas: {len(filas)} {por_tema}", flush=True)
    print(f"Texto asistente más largo: {max_chars} caracteres.",
          flush=True)
    print("Ejemplo suma:", flush=True)
    ej = next(f for f in filas if f["tema"] == "suma")
    print(f"  P: {ej['pregunta']}", flush=True)
    print(f"  R: {ej['texto_asistente']}", flush=True)
    print("Ejemplo identidad:", flush=True)
    ej = next(f for f in filas if f["tema"] == "identidad")
    print(f"  P: {ej['pregunta']}", flush=True)
    print(f"  R: {ej['texto_asistente']}", flush=True)
    ARCHIVO.write_text("\n".join(
        json.dumps(f, ensure_ascii=False) for f in filas) + "\n",
        encoding="utf-8")
    print(f"Escrito en {ARCHIVO}.", flush=True)


if __name__ == "__main__":
    main()
