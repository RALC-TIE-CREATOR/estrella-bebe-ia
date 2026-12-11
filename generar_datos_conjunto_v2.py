# Datos conjuntos v2 para el LoRA conjunto de Estrella (2026-12-09).
#
# POR QUÉ V2:
#   La v1 pasó suma 50/50, signos 45/50 y multiplicar 50/50,
#   pero resta quedó en 30/50 (mínimo 45). Los 20 fallos son
#   todos errores de UN dígito en la cadena de prestadas
#   (ej. 9954-945 → dijo 9909, esperado 9009: se le pierde
#   la prestada que baja el millar). Signos pasó justo (45)
#   con el mismo patrón de fallos. La prestada es lo más
#   difícil del paquete y con 100 ejemplos no generaliza.
#
# QUÉ CAMBIA EN V2 (560 filas):
#   - +100 filas NUEVAS de resta (semilla 11, parejas nuevas,
#     a de 4 cifras y b de 3, como el examen) → 200 de resta.
#   - +50 filas NUEVAS de signos (semilla 11, parejas nuevas,
#     4 formas en rotación) → 150 de signos.
#   - Suma (100), multiplicar (100) e identidad (10) iguales.
#   - Las filas nuevas TAMBIÉN se agregan a los archivos por
#     tema (datos_entrenamiento_resta.jsonl y
#     datos_entrenamiento_signos.jsonl), porque el examen
#     ciego excluye los números de esos archivos: si no se
#     agregaran, el examen podría preguntar lo entrenado.
#     Esos archivos ya no describen solo el LoRA viejo de
#     cada tema, sino el conjunto de entrenamiento vigente.
#
# VERIFICACIÓN (antes de escribir nada):
#   - Cada respuesta se recalcula con Python desde la
#     pregunta; los pasos "escribo N" reconstruyen la clave.
#   - Sin parejas repetidas dentro de cada tema.
#
# USO (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python generar_datos_conjunto_v2.py

import json
import random
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
V1 = CARPETA / "datos_entrenamiento_conjunto.jsonl"
V2 = CARPETA / "datos_entrenamiento_conjunto_v2.jsonl"
ARCHIVO_RESTA = CARPETA / "datos_entrenamiento_resta.jsonl"
ARCHIVO_SIGNOS = CARPETA / "datos_entrenamiento_signos.jsonl"

sys.path.insert(0, str(CARPETA))
from generar_datos_conjunto import APERTURAS  # noqa: E402
from arreglar_datos_resta import pasos_resta  # noqa: E402
import generar_datos_signos as gen_signos  # noqa: E402


def _reconstruye(pasos: list) -> int:
    """Los dígitos 'escribo N' reconstruyen el resultado."""
    total = 0
    columna = 0
    for paso in pasos:
        m = re.search(r"escribo (\d+)", paso)
        if not m:
            continue
        total += int(m.group(1)) * (10 ** columna)
        columna += 1
    return total


def _nuevas_resta(n: int = 100, semilla: int = 11) -> list:
    """100 restas nuevas: a 4 cifras, b 3 cifras, parejas nuevas."""
    viejas = [json.loads(l) for l in
              ARCHIVO_RESTA.read_text(encoding="utf-8").splitlines()
              if l.strip()]
    usados = set()
    for f in viejas:
        m = re.search(r"(\d+)-(\d+)", f["pregunta"])
        usados.add((int(m.group(1)), int(m.group(2))))
    rnd = random.Random(semilla)
    filas = []
    intentos = 0
    while len(filas) < n and intentos < n * 200:
        intentos += 1
        a = rnd.randint(1000, 9999)
        b = rnd.randint(100, 999)
        if a <= b or (a, b) in usados:
            continue
        usados.add((a, b))
        clave = a - b
        pasos = pasos_resta(a, b)
        assert _reconstruye(pasos) == clave, (a, b, pasos, clave)
        filas.append({
            "instruccion": ("Eres un bebé IA que está aprendiendo "
                            "a sumar y restar. No adivines."),
            "pregunta": f"¿cuánto es {a}-{b}?",
            "procedimiento": pasos,
            "respuesta": str(clave),
        })
    if len(filas) < n:
        raise ValueError(f"Solo salieron {len(filas)} restas nuevas.")
    return filas


def _nuevas_signos(n: int = 50, semilla: int = 11) -> list:
    """50 signos nuevos: parejas (a, b) que no están en las 100."""
    viejas = [json.loads(l) for l in
              ARCHIVO_SIGNOS.read_text(encoding="utf-8").splitlines()
              if l.strip()]
    usados = set()
    for f in viejas:
        m = re.search(r"(-?\d+)([+-])(\d+)", f["pregunta"])
        a = int(m.group(1))
        b = int(m.group(3)) if m.group(2) == "+" else -int(m.group(3))
        usados.add((a, b))
    candidatas = gen_signos.generar(200, semilla=semilla)
    filas = []
    for f in candidatas:
        m = re.search(r"(-?\d+)([+-])(\d+)", f["pregunta"])
        a = int(m.group(1))
        b = int(m.group(3)) if m.group(2) == "+" else -int(m.group(3))
        if (a, b) in usados:
            continue
        usados.add((a, b))
        filas.append(f)
        if len(filas) == n:
            break
    if len(filas) < n:
        raise ValueError(f"Solo salieron {len(filas)} signos nuevos.")
    gen_signos.verificar(filas)
    return filas


def _a_formato_conjunto(fila: dict, tema: str, indice: int) -> dict:
    """Una fila por tema, al formato conjunto (apertura + pasos)."""
    apertura = APERTURAS[tema][indice % len(APERTURAS[tema])]
    pasos = " ".join(fila["procedimiento"])
    respuesta = fila["respuesta"]
    return {
        "tema": tema,
        "pregunta": fila["pregunta"],
        "respuesta": respuesta,
        "texto_asistente": f"{apertura} {pasos} Son {respuesta}.",
    }


def main() -> None:
    viejas = [json.loads(l) for l in
              V1.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(viejas) == 410, len(viejas)
    nuevas_resta = _nuevas_resta()
    nuevas_signos = _nuevas_signos()
    print(f"Restas nuevas: {len(nuevas_resta)}, "
          f"signos nuevos: {len(nuevas_signos)}.", flush=True)

    # Las filas nuevas también van a los archivos por tema,
    # para que el examen ciego siga sin preguntar lo entrenado.
    with ARCHIVO_RESTA.open("a", encoding="utf-8") as f:
        for fila in nuevas_resta:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    with ARCHIVO_SIGNOS.open("a", encoding="utf-8") as f:
        for fila in nuevas_signos:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print("Archivos por tema actualizados (resta 200, signos 150).",
          flush=True)

    filas = list(viejas)
    for j, fila in enumerate(nuevas_resta):
        filas.append(_a_formato_conjunto(fila, "resta", 100 + j))
    for j, fila in enumerate(nuevas_signos):
        filas.append(_a_formato_conjunto(fila, "signos", 100 + j))
    assert len(filas) == 560, len(filas)
    # Sin parejas repetidas por tema en el conjunto final.
    vistos = set()
    for f in filas:
        llave = (f["tema"], f["pregunta"])
        assert llave not in vistos, f"Pareja repetida: {llave}"
        vistos.add(llave)
    rnd = random.Random(7)
    rnd.shuffle(filas)
    por_tema = {}
    for f in filas:
        por_tema[f["tema"]] = por_tema.get(f["tema"], 0) + 1
    print(f"Filas v2: {len(filas)} {por_tema}", flush=True)
    print(f"Texto asistente más largo: "
          f"{max(len(f['texto_asistente']) for f in filas)} caracteres.",
          flush=True)
    V2.write_text("\n".join(
        json.dumps(f, ensure_ascii=False) for f in filas) + "\n",
        encoding="utf-8")
    print(f"Escrito en {V2}.", flush=True)


if __name__ == "__main__":
    main()
