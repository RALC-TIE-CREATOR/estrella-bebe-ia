# Parche: ceguera por pareja para multiplicación (2026-12-09).
# Los 90 números de 2 cifras ya salieron TODOS en episodios
# de suma, resta y signos, así que el filtro por número de
# generar_ejercicios dejaba 0 ejercicios para multiplicar
# (y el generador de datos, 0 filas). Pero el bebé nunca
# practicó multiplicaciones: lo nuevo es la pareja (a, b),
# no los factores sueltos. Para multiplicar, la ceguera es
# por pareja: el examen nunca repite un ejercicio entrenado,
# y dentro de un mismo examen no se repite pareja.
import re
from pathlib import Path

BASE = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
p = BASE / "aprendizaje.py"
t = p.read_text(encoding="utf-8")

# 1) Helper de parejas entrenadas, junto a _numeros_entrenados.
viejo_helper = '''def examen_ciego(tema: str, carpeta: Path = None,'''
nuevo_helper = '''def _pares_entrenados(tema: str, base: Path = None) -> set:
    """Parejas (a, b) del archivo de entrenamiento, para que
    el examen nunca repita el ejercicio entrenado. Para
    multiplicar la ceguera es por pareja, no por número."""
    base = Path(base) if base else CARPETA
    archivo = base / f"datos_entrenamiento_{tema}.jsonl"
    pares = set()
    if not archivo.exists():
        return pares
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        try:
            dato = json.loads(linea)
        except Exception:
            continue
        m = re.search(r"(\\d+)x(\\d+)", str(dato.get("pregunta", "")))
        if m:
            pares.add((int(m.group(1)), int(m.group(2))))
    return pares


def examen_ciego(tema: str, carpeta: Path = None,'''
assert t.count(viejo_helper) == 1, t.count(viejo_helper)
t = t.replace(viejo_helper, nuevo_helper)

# 2) En generar_ejercicios: cargar las parejas entrenadas
# una sola vez antes del bucle, y en el bucle excluir por
# pareja para multiplicar (y no repetir pareja en la misma
# tanda); para los demás temas sigue el filtro por número.
viejo_loop = '''    rnd = random.Random(semilla)
    vistos = numeros_vistos or set()
    ejercicios = []
    intentos = 0'''
nuevo_loop = '''    rnd = random.Random(semilla)
    vistos = numeros_vistos or set()
    ejercicios = []
    intentos = 0
    pares_entrenados = (_pares_entrenados(tema)
                        if tema == "multiplicar" else set())'''
assert t.count(viejo_loop) == 1, t.count(viejo_loop)
t = t.replace(viejo_loop, nuevo_loop)

viejo_check = '''        if a in vistos or b in vistos:
            continue
        ejercicios.append((a, b, esperado))'''
nuevo_check = '''        if tema == "multiplicar":
            if (a, b) in pares_entrenados:
                continue
            if (a, b) in {(x, y) for x, y, _ in ejercicios}:
                continue
        elif a in vistos or b in vistos:
            continue
        ejercicios.append((a, b, esperado))'''
assert t.count(viejo_check) == 1, t.count(viejo_check)
t = t.replace(viejo_check, nuevo_check)

p.write_text(t, encoding="utf-8")
print("PARCHE-MULTIPLICAR-PARES-OK")
