"""Diagnóstico 2: qué formato de pregunta sí contesta el modelo."""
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
    return {"content": (msg.get("content") or "")[:200],
            "thinking": (msg.get("thinking") or "")[:200],
            "eval": d.get("eval_count")}


BEBE = ("Eres un bebé IA aprendiendo a dividir con resto. Responde SOLO "
        "con el número resultado, sin texto.")
BEBE_REGLA = ("Eres un bebé IA aprendiendo a dividir con resto. Regla: "
              "para dividir con resto, busca cuántas veces cabe el divisor "
              "en el dividendo sin pasarte; multiplica y resta; lo que "
              "sobra es el resto, menor que el divisor. Responde SOLO con "
              "el número resultado, sin texto.")
PASOS = ("Eres un bebé IA aprendiendo a dividir con resto. Resuelve paso "
         "a paso, un paso por línea, sin saltarte ningún paso, y termina "
         "con el número resultado solo en la última línea.")

print("F1 bebe + 61/8 think=False x2:")
for _ in range(2):
    print("  ", chat(BEBE, "¿cuánto es 61/8?"))
print("F2 bebe + 61/8 think=True:")
print("  ", chat(BEBE, "¿cuánto es 61/8?", think=True))
print("F3 pasos + 61/8 think=False:")
print("  ", chat(PASOS, "¿cuánto es 61/8?"))
print("F4 bebe + palabra cabe think=False:")
print("  ", chat(BEBE, "¿cuántas veces cabe 8 en 61?"))
print("F5 bebe+regla + 61/8 con resto think=False:")
print("  ", chat(BEBE_REGLA, "¿cuánto es 61/8 con resto?"))
print("F6 pasos + 61/8 con resto think=False:")
print("  ", chat(PASOS, "¿cuánto es 61/8 con resto?"))
print("F7 pasos + 61/8 con resto think=True:")
print("  ", chat(PASOS, "¿cuánto es 61/8 con resto?", think=True))
print("F8 bebe suma 427+751 (control, con identidad):")
print("  ", chat("Eres un bebé IA aprendiendo a sumar por columnas con "
                 "llevada. Responde SOLO con el número resultado, sin "
                 "texto.", "¿cuánto es 427+751?"))
