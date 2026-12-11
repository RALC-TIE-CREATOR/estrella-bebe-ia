# Parche 6: el modo corto no debe decir "SOLO con el resultado"
# (2026-12-08). El modelo nuevo (suma+resta+signos) se calla
# cuando el sistema le dice que responda SOLO con el resultado:
# en el chat devuelve vacío (eval 1) y en "correcto" también.
# Probado: con "Habla corto y con cariño" sí contesta; con la
# frase "responde SOLO con el resultado" se calla. El modo
# corto no vive en el sistema: Python ya responde "Son N."
# con el último valor de la herramienta, así que la frase
# sobra y solo estorba. Se quita y queda el "corto y con
# cariño" que ya estaba antes.
# Además: _extraer_operacion no entendía el menos inicial:
# "-38-17" lo leía como restar(38,17)=21. Ahora el primer
# número puede llevar su menos: restar(-38,17)=-55.
from pathlib import Path

BASE = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
p = BASE / "agente_bebe.py"
t = p.read_text(encoding="utf-8")

viejo_modo = '''                  "MODO CORTO: responde SOLO con el resultado, sin "
                  "explicar los pasos. Si te piden el desarrollo, "
                  "entonces sí explícalo paso a paso. "
'''
assert t.count(viejo_modo) == 1, t.count(viejo_modo)
t = t.replace(viejo_modo, "")

viejo_regex = '''    m = re.search(r"(\\d+)\\s*([+\\-x*/])\\s*(\\d+)", texto)'''
nuevo_regex = '''    # El primer número puede llevar su menos ("-38-17" es
    # restar(-38, 17), no restar(38, 17)).
    m = re.search(r"(-?\\d+)\\s*([+\\-x*/])\\s*(\\d+)", texto)'''
assert t.count(viejo_regex) == 1, t.count(viejo_regex)
t = t.replace(viejo_regex, nuevo_regex)

p.write_text(t, encoding="utf-8")
print("PARCHE-MODO-CORTO-OK")
