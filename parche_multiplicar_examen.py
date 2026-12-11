# Parche: examen ciego para multiplicación (2026-12-09).
# generar_ejercicios solo sabía suma/resta/resta_negativo y
# signos; para "multiplicar" caía en el "else" de suma y el
# examen preguntaba sumas, no multiplicaciones. Y examen_ciego
# armaba la pregunta con un operador fijo ("-" si "resta" en
# tema, "+" si no), que no sirve para multiplicar.
# Arreglo: generar_ejercicios("multiplicar") devuelve (a, b,
# a*b) con a y b de 2 cifras (10..99), como los datos de
# entrenamiento; y el operador del examen es "x" para
# multiplicar. La pregunta queda "¿cuánto es 27x15?" y el
# registro de fallos ya usa f"{a}{operador}{b}", así que
# también sale con "x" sin tocarlo.
import re
from pathlib import Path

BASE = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
p = BASE / "aprendizaje.py"
t = p.read_text(encoding="utf-8")

viejo_gen = '''        if tema == "signos":'''
nuevo_gen = '''        if tema == "multiplicar":
            # Multiplicar por columnas: a y b de 2 cifras,
            # clave = a*b. Igual que los datos de
            # generar_datos_multiplicar.py (semilla 7).
            a = rnd.randint(10, 99)
            b = rnd.randint(10, 99)
            esperado = a * b
        elif tema == "signos":'''
assert t.count(viejo_gen) == 1, t.count(viejo_gen)
t = t.replace(viejo_gen, nuevo_gen)

viejo_op = '''    operador = "-" if "resta" in tema else "+"'''
nuevo_op = '''    operador = ("x" if "multiplicar" in tema else
                "-" if "resta" in tema else "+")'''
# La línea aparece dos veces: en generar_datos_entrenamiento
# y en examen_ciego. Las dos deben decir "x" para multiplicar.
assert t.count(viejo_op) == 2, t.count(viejo_op)
t = t.replace(viejo_op, nuevo_op)

p.write_text(t, encoding="utf-8")
print("PARCHE-MULTIPLICAR-EXAMEN-OK")
