# Arreglar los datos de entrenamiento LoRA (suma) — 2026-12-06
#
# POR QUÉ EXISTE:
#   El primer LoRA de suma entrenó con datos cuyo procedimiento
#   era una frase genérica para los 100 ejercicios:
#     "Suma o resta por columnas, con llevada o prestada.
#      El resultado es la suma o la resta."
#   El LoRA aprendió a decir esa frase, no a sumar por columnas.
#   El examen después salió 28/50 (mínimo 45): no pasa.
#   La culpa es del material, no del bebé.
#
# QUÉ HACE:
#   Lee datos_entrenamiento_suma.jsonl (los mismos 100 ejercicios,
#   las mismas preguntas, el mismo orden) y reescribe SOLO el campo
#   "procedimiento" de cada fila, con los pasos reales de la suma
#   por columnas, calculados por Python (la clave es la aritmética,
#   no el modelo). Verifica que a+b == respuesta en cada fila; si
#   una sola fila no cuadra, no escribe nada.
#
#   Los pasos siguen la regla que el bebé ya domina por
#   procedimiento ("se suman las unidades, luego las decenas, con
#   llevada"), con los números de verdad en cada paso:
#     27+15 -> ["Sumo las unidades: 7+5=12, escribo 2 y llevo 1.",
#                "Sumo las decenas: 2+1+1=4, escribo 4."]
#   El texto de entrenamiento queda corto (unas 40 fichas), muy
#   por debajo del límite de 128 del entrenamiento, y termina en
#   "Respuesta: N", que es lo que el examen lee (el último número).
#
# CÓMO SE USA (en la carpeta Lira 2.0, en WSL2):
#   .venv-entrenar/bin/python arreglar_datos_suma.py
#   Después, volver a entrenar:
#   .venv-entrenar/bin/python entrenar_lora.py suma
#
#   Antes de escribir, guarda copia del archivo original en
#   datos_entrenamiento_suma_v1_frase.jsonl.
#
# PRUEBA (sin tocar ningún archivo del bebé):
#   python3 arreglar_datos_suma.py --auto-prueba
#   Genera datos de muestra en /tmp, los arregla y comprueba
#   los pasos y las respuestas contra la aritmética de Python.

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO = CARPETA / "datos_entrenamiento_suma.jsonl"
RESPALDO = CARPETA / "datos_entrenamiento_suma_v1_frase.jsonl"

NOMBRES_COLUMNA = ["unidades", "decenas", "centenas", "millares",
                   "decenas de millar", "centenas de millar"]


def pasos_suma(a: int, b: int) -> list:
    """Los pasos reales de a+b por columnas, con llevada.

    Cada paso nombra la columna, la suma que se hace (con la
    llevada que entra, si la hay), el dígito que se escribe y
    la llevada que sale. En la última columna se escribe la
    suma entera; si queda llevada después, se abre una columna
    nueva. Todo calculado por Python, nada inventado.
    """
    digitos_a = [int(d) for d in str(a)][::-1]
    digitos_b = [int(d) for d in str(b)][::-1]
    n_columnas = max(len(digitos_a), len(digitos_b))
    pasos = []
    llevada = 0
    columna = 0
    while columna < n_columnas or llevada:
        da = digitos_a[columna] if columna < len(digitos_a) else 0
        db = digitos_b[columna] if columna < len(digitos_b) else 0
        suma = da + db + llevada
        nombre = NOMBRES_COLUMNA[columna]
        if llevada:
            sumando = f"{da}+{db}+{llevada}={suma}"
        else:
            sumando = f"{da}+{db}={suma}"
        # La última columna se escribe entera (si la suma
        # tiene dos cifras, son el final del número); las
        # demás escriben un dígito y pasan la llevada.
        ultima = columna >= n_columnas - 1
        if ultima:
            pasos.append(f"Sumo las {nombre}: {sumando}, "
                         f"escribo {suma}.")
            llevada = 0
        elif suma >= 10:
            pasos.append(f"Sumo las {nombre}: {sumando}, "
                         f"escribo {suma % 10} y llevo 1.")
            llevada = 1
        else:
            pasos.append(f"Sumo las {nombre}: {sumando}, "
                         f"escribo {suma}.")
            llevada = 0
        columna += 1
        if columna > 6:
            raise ValueError(f"Suma demasiado grande: {a}+{b}.")
    return pasos


def _extraer_sumandos(pregunta: str) -> tuple:
    """De "¿cuánto es 27+15?" saca (27, 15)."""
    m = re.search(r"(\d+)\s*\+\s*(\d+)", pregunta)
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
        a, b = _extraer_sumandos(fila["pregunta"])
        esperado = a + b
        if int(fila["respuesta"]) != esperado:
            raise ValueError(
                f"Fila {i}: la clave dice {fila['respuesta']} "
                f"pero {a}+{b}={esperado}. No se escribe nada.")
        pasos = pasos_suma(a, b)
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
              "generar_datos_entrenamiento('suma') en "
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
    print("Ahora vuelve a entrenar: "
          ".venv-entrenar/bin/python entrenar_lora.py suma")
    return 0


def _auto_prueba() -> int:
    """Prueba determinista: datos de muestra, sin modelo."""
    casos = [(27, 15, 42), (999, 999, 1998), (5, 3, 8),
             (100, 200, 300), (47, 58, 105), (999, 1, 1000),
             (38, 27, 65), (486, 327, 813)]
    with tempfile.TemporaryDirectory() as tmp:
        archivo = Path(tmp) / "datos_entrenamiento_suma.jsonl"
        with archivo.open("w", encoding="utf-8") as f:
            for a, b, esperado in casos:
                f.write(json.dumps({
                    "instruccion": ("Eres un bebé IA que está "
                                    "aprendiendo a sumar y restar. "
                                    "No adivines."),
                    "pregunta": f"¿cuánto es {a}+{b}?",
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
            assert len(texto) < 200, len(texto)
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
