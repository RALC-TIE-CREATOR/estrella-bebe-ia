"""Diagnóstico 3: ¿es el modelo fusionado o es el formato?
Compara base vs fusionado, y prueba la respuesta con pista (repaso)."""
import json
import urllib.request

URL = "http://127.0.0.1:11434/api/chat"
FUS = "estrella-suma-resta-signos-multiplicar"
BASE = "qwen3.5:4b"


def chat(model, system, user, think=False):
    cuerpo = json.dumps({"model": model, "messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": user}],
        "think": think, "options": {"temperature": 0},
        "stream": False}).encode()
    req = urllib.request.Request(
        URL, data=cuerpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    msg = d["message"]
    return {"content": (msg.get("content") or "")[:250],
            "thinking": (msg.get("thinking") or "")[:150],
            "eval": d.get("eval_count")}


BEBE = ("Eres un bebé IA aprendiendo a dividir con resto. Responde SOLO "
        "con el número resultado, sin texto.")
SOLO = "Responde solo con el número, sin palabras."

print("G1 base 427+751 think=False:")
print("  ", chat(BASE, SOLO, "¿cuánto es 427+751?"))
print("G2 base 61/8 think=False:")
print("  ", chat(BASE, SOLO, "¿cuánto es 61/8?"))
print("G3 base palabra resto think=False:")
print("  ", chat(BASE, BEBE, "¿cuántas veces cabe 8 en 61?"))
print("G4 fusionado con PISTA (repaso) think=False:")
pista = ("La vez pasada en este ejercicio dijiste 5 y era 7. "
         "Me equivoqué: dije 5, era 7. Los pasos correctos son "
         "8 cabe 7 veces en 61: 7x8=56., 61-56=5, sobra 5. "
         "Hazlo paso a paso, sin saltarte ningún paso.")
print("  ", chat(FUS, BEBE, pista + "\nAhora hazlo tú: "
                 "¿cuántas veces cabe 8 en 61?"))
print("G5 fusionado con PISTA (repaso) think=True:")
print("  ", chat(FUS, BEBE, pista + "\nAhora hazlo tú: "
                 "¿cuántas veces cabe 8 en 61?", think=True))
print("G6 fusionado, sin 'solo el número', pasos libres think=False:")
print("  ", chat(FUS, "Eres un bebé IA aprendiendo a dividir con resto. "
                 "Responde con el procedimiento y la respuesta.",
                 "¿cuánto es 61/8 con resto?"))
print("G7 fusionado, sin 'solo el número', pasos libres think=True:")
print("  ", chat(FUS, "Eres un bebé IA aprendiendo a dividir con resto. "
                 "Responde con el procedimiento y la respuesta.",
                 "¿cuánto es 61/8 con resto?", think=True))
print("G8 base, pasos libres think=False:")
print("  ", chat(BASE, "Eres un bebé IA aprendiendo a dividir con resto. "
                 "Responde con el procedimiento y la respuesta.",
                 "¿cuánto es 61/8 con resto?"))
