"""Diagnóstico 4: ¿responde el modelo en el formato en que fue entrenado?
Los datos LoRA son: pregunta + pasos + 'Respuesta: N'. Ese es su terreno."""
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
    return {"content": (msg.get("content") or "")[:300],
            "thinking": (msg.get("thinking") or "")[:150],
            "eval": d.get("eval_count")}


BEBE = "Eres Estrella, un bebé IA, hijo de Rubén y Kalinda, hermano de Lira. Habla corto y con cariño, en español."

print("H1 fusionado, charla general:")
print("  ", chat(FUS, BEBE, "Hola, ¿cómo te llamas?"))
print("H2 fusionado, signos (formato que sí funcionaba):")
print("  ", chat(FUS, "Eres un bebé IA aprendiendo a ley de los signos. "
                 "Regla de los signos: si los dos números son negativos, "
                 "se suman y el resultado queda negativo. Si los signos "
                 "son distintos, se resta el chico del grande y el "
                 "resultado lleva el signo del grande. Si los dos son "
                 "positivos, se suman. Responde SOLO con el número "
                 "resultado, sin texto.", "¿cuánto es -38-17?"))
print("H3 fusionado, formato entrenado 27x15:")
print("  ", chat(FUS, BEBE, "¿cuánto es 27x15?"))
print("H4 fusionado, formato entrenado 427+751:")
print("  ", chat(FUS, BEBE, "¿cuánto es 427+751?"))
print("H5 fusionado, resto en formato entrenado:")
print("  ", chat(FUS, BEBE, "¿cuánto es 61/8 con resto?"))
print("H6 base, formato entrenado 27x15 (control):")
print("  ", chat(BASE, BEBE, "¿cuánto es 27x15?"))
print("H7 fusionado, 27x15 con think=True:")
print("  ", chat(FUS, BEBE, "¿cuánto es 27x15?", think=True))
