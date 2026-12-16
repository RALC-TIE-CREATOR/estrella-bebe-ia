"""Verificación en vivo de la Pieza 19 (ruta conversacional).

Corre el agente real (preguntar_al_bebe) con el shim de Ollama:
conversación general, aritmética por su ruta e inglés. La
práctica enrutada se verifica aparte con el Enrutador, porque
carga la base en 4-bit en la GPU.
"""
import json
import time

import agente_bebe
import ollama_shim
from memoria import leer_memoria

agente_bebe.ollama = ollama_shim

PREGUNTAS = [
    "Hola",
    "¿Cómo te llamas?",
    "¿Qué es un perro?",
    "¿De qué color es el cielo?",
    "¿Cuánto es 2804-332?",
    "Hello, what is your name?",
]

if __name__ == "__main__":
    memoria = leer_memoria()
    resultados = []
    for pregunta in PREGUNTAS:
        inicio = time.time()
        respuesta, _ = agente_bebe.preguntar_al_bebe(
            pregunta, [], memoria)
        resultados.append({
            "pregunta": pregunta,
            "respuesta": respuesta,
            "segundos": round(time.time() - inicio, 1),
        })
        print(f"\n>>> {pregunta}\n<<< {respuesta!r}")
    with open("verificacion_conversacional.json", "w",
              encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    print("\nGuardado en verificacion_conversacional.json")
