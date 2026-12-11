# Parche 4 de mamá como maestra (2026-12-08).
# La reproducción controlada (97 bien, 54 mal, 151 ejercicios)
# mostró el mecanismo real, en las respuestas crudas:
#   - Primer intento sin pista, en "-A-B": el modelo solo REPITE
#     el ejercicio ("-38-17" -> "-38-17"), sin calcular. El
#     examen toma el último número y eso es el "eco".
#   - Con pista (que trae los pasos correctos): copia los pasos
#     y acierta. El repaso funciona; el primer intento no.
#   - En "A+B" y mixtos sí hace los pasos por columnas.
# Causa: el respondedor nunca ve la REGLA. La lección la trae
# en su "explicacion", pero la práctica solo le pasa el ejercicio
# pelado. El modelo no sabe cuál es el primer paso en "-A-B"
# y se atasca repitiendo la pregunta.
# Arreglo: para temas con "signo", la regla va en el prompt del
# sistema, antes de la instrucción de resolver paso a paso.
# NOTA HONESTA: mis sondeos previos (17/20, 9/10, 7/8) eran
# INVÁLIDOS — yo llamaba _responder_con_ollama con los
# argumentos al revés ("ley de los signos" como pregunta y el
# ejercicio como tema). El modelo contestaba el ejercicio que
# veía en el prompt del sistema. La reproducción, con el orden
# correcto, es la verdad: 97/151.
from pathlib import Path

BASE = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
p = BASE / "aprender_solo.py"
t = p.read_text(encoding="utf-8")
viejo = '''    es_problema = ("problema" in (tema or "").lower()
                   or "signo" in (tema or "").lower())
    instruccion = ("Resuelve paso a paso, un paso por línea, sin "
                   "saltarte ningún paso, y termina con el número "
                   "resultado solo en la última línea."
                   if es_problema else
                   "Responde SOLO con el número resultado, sin texto.")
    texto_usuario = pregunta if es_problema else f"¿cuánto es {pregunta}?"
    if pista:
        texto_usuario = (f"{pista}\\nAhora hazlo tú: {texto_usuario}")
    try:
        respuesta = ollama.chat(
            model="estrella-suma-resta",
            messages=[
                {"role": "system", "content": "Eres un bebé IA "
                 f"aprendiendo a {tema or 'sumar por columnas con llevada'}. "
                 f"{instruccion}"},'''
nuevo = '''    es_problema = ("problema" in (tema or "").lower()
                   or "signo" in (tema or "").lower())
    es_signos = "signo" in (tema or "").lower()
    instruccion = ("Resuelve paso a paso, un paso por línea, sin "
                   "saltarte ningún paso, y termina con el número "
                   "resultado solo en la última línea."
                   if es_problema else
                   "Responde SOLO con el número resultado, sin texto.")
    # La regla en el prompt: la lección la trae en su
    # "explicacion", pero la práctica solo pasaba el ejercicio
    # pelado y el bebé no sabía cuál era el primer paso en
    # "-A-B", así que repetía la pregunta. Con la regla delante,
    # el primer paso ya no es un misterio.
    regla = ("Regla de los signos: si los dos números son "
             "negativos, se suman y el resultado queda negativo. "
             "Si los signos son distintos, se resta el chico del "
             "grande y el resultado lleva el signo del grande. "
             "Si los dos son positivos, se suman. "
             if es_signos else "")
    texto_usuario = pregunta if es_problema else f"¿cuánto es {pregunta}?"
    if pista:
        texto_usuario = (f"{pista}\\nAhora hazlo tú: {texto_usuario}")
    try:
        respuesta = ollama.chat(
            model="estrella-suma-resta",
            messages=[
                {"role": "system", "content": "Eres un bebé IA "
                 f"aprendiendo a {tema or 'sumar por columnas con llevada'}. "
                 f"{regla}{instruccion}"},'''
assert t.count(viejo) == 1, t.count(viejo)
p.write_text(t.replace(viejo, nuevo), encoding="utf-8")
print("PARCHE-MAMA-4-OK")
