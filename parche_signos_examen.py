# Parche: examen ciego para ley de los signos (2026-12-08).
# generar_ejercicios solo sabía suma/resta/resta_negativo con
# (a, b, esperado) positivos; para "signos" caía en el "else"
# de suma y el examen preguntaba sumas positivas, no la ley
# de los signos. Y examen_ciego armaba la pregunta con un
# operador fijo ("-" si "resta" en tema, "+" si no), que no
# sirve para operandos con signo.
# Arreglo: generar_ejercicios("signos") devuelve (a, b, clave)
# con a y b CON signo (clave = a+b), en las 4 formas; y el
# examen arma la pregunta con el operador que sale del signo
# de b, igual que _texto_ejercicio en generar_datos_signos.py.
import re
from pathlib import Path

BASE = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
p = BASE / "aprendizaje.py"
t = p.read_text(encoding="utf-8")

viejo_gen = '''        if tema == "resta_negativo":'''
nuevo_gen = '''        if tema == "signos":
            # Ley de los signos: a y b con signo, clave = a+b.
            # 4 formas en rotación: -A-B, -A+B, A-B (negativo),
            # A+B. La pregunta se arma con el operador que sale
            # del signo de b (ver _texto_ejercicio).
            forma = ["neg_menos", "neg_mas", "pos_menos_neg",
                     "pos_mas"][len(ejercicios) % 4]
            mag_a = rnd.randint(10, 999)
            mag_b = rnd.randint(10, 999)
            if forma == "neg_menos":
                a, b = -mag_a, -mag_b
            elif forma == "neg_mas":
                a, b = -mag_a, mag_b
            elif forma == "pos_menos_neg":
                if mag_a >= mag_b:
                    mag_a, mag_b = mag_b, mag_a + rnd.randint(1, 50)
                a, b = mag_a, -mag_b
            else:
                a, b = mag_a, mag_b
            esperado = a + b
            if forma == "pos_menos_neg" and esperado >= 0:
                continue
            if forma == "neg_mas" and esperado == 0:
                continue
        elif tema == "resta_negativo":'''
assert t.count(viejo_gen) == 1, t.count(viejo_gen)
t = t.replace(viejo_gen, nuevo_gen)

# El examen: la pregunta y el registro de fallos con el
# operador que sale del signo de b (solo para "signos").
viejo_op = '''    operador = "-" if "resta" in tema else "+"
    for a, b, esperado in ejercicios:
        texto = responder(f"¿cuánto es {a}{operador}{b}?")'''
nuevo_op = '''    def _pregunta_signos(a: int, b: int) -> str:
        op = "+" if b >= 0 else "-"
        return f"¿cuánto es {a}{op}{abs(b)}?"
    operador = "-" if "resta" in tema else "+"
    for a, b, esperado in ejercicios:
        pregunta = (_pregunta_signos(a, b) if tema == "signos"
                    else f"¿cuánto es {a}{operador}{b}?")
        texto = responder(pregunta)'''
assert t.count(viejo_op) == 1, t.count(viejo_op)
t = t.replace(viejo_op, nuevo_op)

viejo_fallo = '''            fallos.append({"ejercicio": f"{a}{operador}{b}",'''
nuevo_fallo = '''            fallos.append({"ejercicio": (_pregunta_signos(a, b)
                                     if tema == "signos" else
                                     f"{a}{operador}{b}"),'''
assert t.count(viejo_fallo) == 1, t.count(viejo_fallo)
t = t.replace(viejo_fallo, nuevo_fallo)

p.write_text(t, encoding="utf-8")
print("PARCHE-SIGNOS-EXAMEN-OK")
