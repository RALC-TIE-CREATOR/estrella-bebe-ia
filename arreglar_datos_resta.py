# Arreglar los datos de entrenamiento LoRA (resta) — 2026-12-07
#
# POR QUÉ EXISTE:
#   Igual que pasó con suma: generar_datos_entrenamiento("resta")
#   deja en los 100 ejercicios el mismo procedimiento genérico
#   para todos ("Suma o resta por columnas, con llevada o
#   prestada. El resultado es la suma o la resta."). Un LoRA
#   entrenado con eso aprende a decir la frase, no a restar
#   por columnas. En suma ese material dio 28/50 en el examen;
#   aquí se arregla ANTES de entrenar, no después.
#
# QUÉ HACE:
#   Lee datos_entrenamiento_resta.jsonl (los mismos 100
#   ejercicios, las mismas preguntas, el mismo orden) y
#   reescribe SOLO el campo "procedimiento" de cada fila, con
#   los pasos reales de la resta por columnas, con prestada,
#   calculados por Python (la clave es la aritmética, no el
#   modelo). Verifica que a-b == respuesta en cada fila; si
#   una sola fila no cuadra, no escribe nada.
#
#   Los pasos siguen la regla que el bebé ya domina por
#   procedimiento ("se restan las unidades, luego las decenas,
#   pidiendo prestada cuando no alcanza"), con los números de
#   verdad en cada paso:
#     43-27 -> ["Resto las unidades: 3 no alcanza para 7, "
#                "pido 1 prestada: 13-7=6, escribo 6.",
#                "Resto las decenas: 4-1-2=1, escribo 1."]
#   El texto de entrenamiento termina en "Respuesta: N", que
#   es lo que el examen lee (el último número).
#
# CÓMO SE USA (en la carpeta Lira 2.0, en WSL2):
#   .venv-entrenar/bin/python arreglar_datos_resta.py
#   Después, entrenar:
#   .venv-entrenar/bin/python entrenar_lora.py resta
#
#   Antes de escribir, guarda copia del archivo original en
#   datos_entrenamiento_resta_v1_frase.jsonl.
#
# PRUEBA (sin tocar ningún archivo del bebé):
#   python3 arreglar_datos_resta.py --auto-prueba
#   Genera datos de muestra en /tmp, los arregla y comprueba
#   los pasos y las respuestas contra la aritmética de Python.

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO = CARPETA / "datos_entrenamiento_resta.jsonl"
RESPALDO = CARPETA / "datos_entrenamiento_resta_v1_frase.jsonl"

NOMBRES_COLUMNA = ["unidades", "decenas", "centenas", "millares",
                   "decenas de millar", "centenas de millar"]


def pasos_resta(a: int, b: int) -> list:
    """Los pasos reales de a-b por columnas, con prestada.

    Cada paso nombra la columna, la resta que se hace (con la
    prestada que entra, si la hay), el dígito que se escribe y
    si se pide prestada a la columna de la izquierda. Todo
    calculado por Python, nada inventado. Solo vale para a>=b
    (los datos de resta son así: el resultado nunca es
    negativo).
    """
    if a < b:
        raise ValueError(f"Resta negativa no cubierta: {a}-{b}.")
    digitos_a = [int(d) for d in str(a)][::-1]
    digitos_b = [int(d) for d in str(b)][::-1]
    n_columnas = max(len(digitos_a), len(digitos_b))
    pasos = []
    prestada = 0
    for columna in range(n_columnas):
        da = digitos_a[columna] if columna < len(digitos_a) else 0
        db = digitos_b[columna] if columna < len(digitos_b) else 0
        nombre = NOMBRES_COLUMNA[columna]
        arriba = da - prestada
        if arriba < db:
            # No alcanza: se pide 1 prestada a la izquierda.
            resto = arriba + 10 - db
            if prestada:
                pasos.append(
                    f"Resto las {nombre}: {da} con la prestada "
                    f"no alcanza para {db}, pido prestada: "
                    f"{da + 10 - prestada}-{db}={resto}, "
                    f"escribo {resto}.")
            else:
                pasos.append(
                    f"Resto las {nombre}: {da} no alcanza para "
                    f"{db}, pido prestada: {da + 10}-{db}={resto}, "
                    f"escribo {resto}.")
            prestada = 1
        else:
            resto = arriba - db
            if prestada:
                pasos.append(
                    f"Resto las {nombre}: {da}-{prestada}-{db}="
                    f"{resto}, escribo {resto}.")
            else:
                pasos.append(
                    f"Resto las {nombre}: {da}-{db}={resto}, "
                    f"escribo {resto}.")
            prestada = 0
    return pasos


def _extraer_resta(pregunta: str) -> tuple:
    """De "¿cuánto es 43-27?" saca (43, 27)."""
    m = re.search(r"(\d+)\s*-\s*(\d+)", pregunta)
    if not m:
        raise ValueError(f"No se entiende la pregunta: {pregunta!r}.")
    return int(m.group(1)), int(m.group(2))


def arreglar(archivo: Path) -> dict:
    """Reescribe el procedimiento de cada fila con los pasos
    reales. Devuelve el resumen. No escribe nada si una fila
    no cuadra con la aritmética de Python."""
    filas = [json.loads(l) for l in archivo.read_text(
        encoding="utf-8").splitlines() if l.strip()]
    if not filas:
        raise ValueError(f"Datos vacíos en {archivo}.")
    corregidas = []
    max_caracteres = 0
    for i, fila in enumerate(filas):
        a, b = _extraer_resta(fila["pregunta"])
        esperado = a - b
        if int(fila["respuesta"]) != esperado:
            raise ValueError(
                f"Fila {i}: la clave dice {fila['respuesta']} "
                f"pero {a}-{b}={esperado}. No se escribe nada.")
        pasos = pasos_resta(a, b)
        nueva = dict(fila)
        nueva["procedimiento"] = pasos
        texto = (f"{fila['pregunta']} {' '.join(pasos)} "
                 f"Respuesta: {fila['respuesta']}")
        max_caracteres = max(max_caracteres, len(texto))
        corregidas.append(nueva)
    return {"filas": len(corregidas), "corregidas": corregidas,
            "max_caracteres_texto": max_caracteres}


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--auto-prueba":
        return _auto_prueba()
    if not ARCHIVO.exists():
        print(f"No hay datos en {ARCHIVO}: corre primero "
              "generar_datos_entrenamiento('resta') en "
              "aprendizaje.py.")
        return 1
    if RESPALDO.exists():
        print(f"Ya existe el respaldo {RESPALDO}: no se "
              "sobrescribe. Bórralo a mano si quieres volver "
              "a arreglar desde la frase genérica.")
        return 1
    resultado = arreglar(ARCHIVO)
    shutil.copy2(ARCHIVO, RESPALDO)
    with ARCHIVO.open("w", encoding="utf-8") as f:
        for fila in resultado["corregidas"]:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"Filas: {resultado['filas']}.")
    print(f"Original guardado en {RESPALDO}.")
    print(f"Texto de entrenamiento más largo: "
          f"{resultado['max_caracteres_texto']} caracteres "
          "(límite 128 fichas: sobra).")
    print("Ejemplo:")
    ejemplo = resultado["corregidas"][0]
    print(f"  {ejemplo['pregunta']} "
          f"{' '.join(ejemplo['procedimiento'])} "
          f"Respuesta: {ejemplo['respuesta']}")
    print("Ahora entrena: "
          ".venv-entrenar/bin/python entrenar_lora.py resta")
    return 0


def _auto_prueba() -> int:
    """Prueba determinista: datos de muestra, sin modelo."""
    casos = [(43, 27, 16), (1000, 1, 999), (2804, 332, 2472),
             (1197, 405, 792), (8855, 75, 8780), (500, 7, 493),
             (100, 99, 1), (2000, 1999, 1), (5, 3, 2),
             (100, 200 - 100, 0)]
    with tempfile.TemporaryDirectory() as tmp:
        archivo = Path(tmp) / "datos_entrenamiento_resta.jsonl"
        with archivo.open("w", encoding="utf-8") as f:
            for a, b, esperado in casos:
                f.write(json.dumps({
                    "instruccion": ("Eres un bebé IA que está "
                                    "aprendiendo a sumar y restar. "
                                    "No adivines."),
                    "pregunta": f"¿cuánto es {a}-{b}?",
                    "procedimiento": [
                        "Suma o resta por columnas, con llevada "
                        "o prestada.",
                        "El resultado es la suma o la resta."],
                    "respuesta": str(esperado)}) + "\n")
        resultado = arreglar(archivo)
        assert resultado["filas"] == len(casos), resultado["filas"]
        for fila, (a, b, esperado) in zip(resultado["corregidas"],
                                          casos):
            pasos = fila["procedimiento"]
            # La respuesta se reconstruye con lo que escriben
            # los pasos: cada "escribo N" vale N * 10^columna.
            reconstruido = 0
            for i, paso in enumerate(pasos):
                m = re.search(r"escribo (\d+)", paso)
                assert m, paso
                reconstruido += int(m.group(1)) * (10 ** i)
            assert reconstruido == esperado, (pasos, reconstruido)
            assert int(fila["respuesta"]) == esperado
            texto = (f"{fila['pregunta']} {' '.join(pasos)} "
                     f"Respuesta: {fila['respuesta']}")
            # El entrenamiento corta en 128 fichas; un texto
            # en español de 400 caracteres son unas 100 fichas.
            assert len(texto) < 400, len(texto)
        # Casos que se miran a mano en la salida:
        for fila in resultado["corregidas"][:3]:
            print(f"  {fila['pregunta']} "
                  f"{' '.join(fila['procedimiento'])} "
                  f"Respuesta: {fila['respuesta']}")
        print(f"Auto-prueba: {resultado['filas']}/{len(casos)} "
              "filas con pasos reales y respuestas correctas. OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
