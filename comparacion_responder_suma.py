"""Comparacion de fidelidad: respondedor ORIGINAL de entrenar_lora.py
(_responder_con_lora, camino crudo 4-bit) contra los resultados del
enrutador para lora_suma. Si da las mismas respuestas (mismos fallos),
el enrutador es fiel y el 18/50 es del adaptador viejo, no del router.
Uso: .venv-entrenar/bin/python -u comparacion_responder_suma.py
"""
import json
import re
from pathlib import Path

from entrenar_lora import _responder_con_lora

PREGUNTAS = [
    ("427+751", 1178),
    ("378+955", 1333),
    ("128+896", 1024),
    ("179+627", 806),
    ("982+751", 1733),
]

if __name__ == "__main__":
    print("Cargando respondedor ORIGINAL (entrenar_lora._responder_con_lora) para lora_suma...", flush=True)
    responder = _responder_con_lora(Path("lora_suma"))
    resultados = []
    for pregunta, esperado in PREGUNTAS:
        crudo = responder(f"¿cuánto es {pregunta}?")
        numeros = re.findall(r"-?\d+", crudo)
        dijo = int(numeros[-1]) if numeros else None
        print(f"  {pregunta}: esperado {esperado} | dijo {dijo} | bien: {dijo == esperado}", flush=True)
        print(f"    crudo (primeros 200): {crudo[:200]!r}", flush=True)
        resultados.append({"ejercicio": pregunta, "esperado": esperado, "dijo": dijo, "crudo": crudo})
    Path("comparacion_responder_suma.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Guardado en comparacion_responder_suma.json", flush=True)
