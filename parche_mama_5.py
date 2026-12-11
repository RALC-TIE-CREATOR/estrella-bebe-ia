# Parche 5 de mamá como maestra (2026-12-08).
# El sondeo con el orden CORRECTO mostró que el formato
# "paso a paso" es el que produce el eco: con la instrucción
# de resolver paso a paso, el modelo se atasca y solo repite
# el ejercicio (1/12). Con "SOLO el número" no hay ecos:
# 8/12, y los 4 fallos son errores de suma (3 cifras), no
# de la regla. La regla en el prompt se queda (no estorba).
# Arreglo: "ley de los signos" vuelve a "SOLO el número";
# solo los problemas en varios pasos usan el formato largo.
from pathlib import Path

BASE = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
p = BASE / "aprender_solo.py"
t = p.read_text(encoding="utf-8")
viejo = '''    es_problema = ("problema" in (tema or "").lower()
                   or "signo" in (tema or "").lower())'''
nuevo = '''    # Parche 5: "signo" NO va paso a paso — ese formato es el
    # que produce el eco (el modelo repite el ejercicio). Solo
    # los problemas en varios pasos usan el formato largo.
    es_problema = "problema" in (tema or "").lower()'''
assert t.count(viejo) == 1, t.count(viejo)
p.write_text(t.replace(viejo, nuevo), encoding="utf-8")
print("PARCHE-MAMA-5-OK")
