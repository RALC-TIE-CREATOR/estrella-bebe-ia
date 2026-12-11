"""Diagnóstico: ¿por qué el modelo contesta vacío a veces?"""
import json
import urllib.request

URL = "http://127.0.0.1:11434/api/chat"
M = "estrella-suma-resta-signos-multiplicar"


def chat(system, user, think=False):
    cuerpo = json.dumps({"model": M, "messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": user}],
        "think": think, "options": {"temperature": 0},
        "stream": False}).encode()
    req = urllib.request.Request(
        URL, data=cuerpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    msg = d["message"]
    return {
        "content": msg.get("content"),
        "thinking": (msg.get("thinking") or "")[:100],
        "done_reason": d.get("done_reason"),
        "eval": d.get("eval_count"),
    }


print("E1 427+751 think=False x3:")
for _ in range(3):
    print("  ", chat("Responde solo con el número, sin palabras.",
                     "¿cuánto es 427+751?"))
print("E2 27+15 estilo aprender_solo x2:")
for _ in range(2):
    print("  ", chat("Eres un bebé IA aprendiendo a sumar por columnas "
                     "con llevada. Responde SOLO con el número resultado, "
                     "sin texto.", "¿cuánto es 27+15?"))
print("E3 427+751 think=True:")
print("  ", chat("Responde solo con el número, sin palabras.",
                 "¿cuánto es 427+751?", think=True))
print("E4 sin system, 27+15:")
print("  ", chat("", "¿cuánto es 27+15?"))
print("E5 61/8 think=True:")
print("  ", chat("Responde solo con el número, sin palabras.",
                 "¿cuánto es 61/8?", think=True))
print("E6 resto con pasos think=False:")
print("  ", chat("Eres un bebé IA aprendiendo a dividir con resto. "
                 "Resuelve paso a paso, un paso por línea, sin saltarte "
                 "ningún paso, y termina con el número resultado solo en "
                 "la última línea.",
                 "¿cuántas veces cabe 8 en 61?"))
print("E7 resto con pasos think=True:")
print("  ", chat("Eres un bebé IA aprendiendo a dividir con resto. "
                 "Resuelve paso a paso, un paso por línea, sin saltarte "
                 "ningún paso, y termina con el número resultado solo en "
                 "la última línea.",
                 "¿cuántas veces cabe 8 en 61?", think=True))
