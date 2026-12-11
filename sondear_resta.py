# Sondeo rápido del LoRA de resta — 2026-12-07
#
# 8 preguntas de resta a mano al LoRA guardado en lora_resta,
# con las respuestas completas, para ver en qué tipo de restas
# falla: sin prestada, con prestada simple, con cadena de
# prestadas por ceros. No entrena nada, solo pregunta.
#
# Uso (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python -u sondear_resta.py
# La salida va a sondeo_resta.log en la misma carpeta.

import sys
from pathlib import Path

CARPETA = Path(__file__).parent
sys.path.insert(0, str(CARPETA))
import entrenar_lora as E

PREGUNTAS = [
    ("¿cuánto es 43-27?", 16),      # prestada simple
    ("¿cuánto es 85-13?", 72),      # sin prestada
    ("¿cuánto es 1000-1?", 999),    # cadena de prestadas por ceros
    ("¿cuánto es 2804-332?", 2472),  # prestada en decenas
    ("¿cuánto es 500-7?", 493),     # prestada con ceros
    ("¿cuánto es 92-18?", 74),      # prestada simple
    ("¿cuánto es 345-128?", 217),   # mixto
    ("¿cuánto es 100-99?", 1),      # casi todo prestado
]


def main() -> None:
    responder = E._responder_con_lora(CARPETA / "lora_resta")
    for pregunta, esperado in PREGUNTAS:
        out = responder(pregunta)
        print(f"PREGUNTA: {pregunta} (esperado {esperado})",
              flush=True)
        print(f"RESPUESTA: {out}", flush=True)
        print("---", flush=True)
    print("SONDEO-TERMINADO", flush=True)


if __name__ == "__main__":
    main()
