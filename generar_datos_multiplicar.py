# Generar los datos de entrenamiento LoRA para multiplicación
# (2026-12-09). Cuarto LoRA de Estrella, hecho con Rubén paso
# a paso: él corre los comandos, Kalinda guía.
#
# QUÉ HACE:
#   Escribe datos_entrenamiento_multiplicar.jsonl con 100
#   filas: a de 2 cifras (10..99) por b de 2 cifras (10..99).
#   Cada fila lleva el procedimiento REAL por columnas,
#   calculado por Python: los dos productos parciales (uno
#   por cifra de b) y la suma de los parciales con pasos_suma
#   (reutilizado del arreglador de suma). Verifica que a*b ==
#   clave en cada fila y que los pasos reconstruyen la clave;
#   si una fila no cuadra, no escribe nada. La semilla es 7,
#   como suma, resta y signos. No filtra por números vistos
#   en episodios (los 90 de 2 cifras ya salieron todos en
#   sumas y restas): la ceguera es por pareja, cada (a, b)
#   es un ejercicio nuevo porque el bebé nunca multiplicó.
#
# CÓMO SE USA (en la carpeta Lira 2.0, en WSL2):
#   .venv-entrenar/bin/python generar_datos_multiplicar.py
#   Después, entrenar:
#   .venv-entrenar/bin/python entrenar_lora.py multiplicar
#
# PRUEBA (sin tocar ningún archivo del bebé):
#   python3 generar_datos_multiplicar.py --auto-prueba

import json
import random
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO = CARPETA / "datos_entrenamiento_multiplicar.jsonl"


def pasos_multiplicar(a: int, b: int) -> list:
    """Los pasos reales de a×b por columnas, con Python.

    Un parcial por cifra de b, de derecha a izquierda, y la
    suma de los parciales con los pasos por columnas de suma.
    Ejemplo 27x15: "Multiplico 27 por 5: 135. Multiplico 27
    por 1 decena: 270. Sumo las unidades: 5+0=5, escribo 5..."
    """
    from arreglar_datos_suma import pasos_suma
    digitos_b = [int(d) for d in str(b)][::-1]
    parciales = []
    pasos = []
    for pos, d in enumerate(digitos_b):
        parcial = a * d * (10 ** pos)
        parciales.append(parcial)
        if pos == 0:
            pasos.append(f"Multiplico {a} por {d}: {parcial}.")
        else:
            nombre = "decena" if pos == 1 else "centena"
            pasos.append(f"Multiplico {a} por {d} {nombre}: "
                         f"{parcial}.")
    if len(parciales) == 1:
        return pasos
    suma = parciales[0]
    for parcial in parciales[1:]:
        pasos += pasos_suma(suma, parcial)
        suma += parcial
    return pasos


def generar(n: int = 100, semilla: int = 7) -> list:
    """100 filas con clave de Python. No se filtra por números
    vistos en episodios: el bebé nunca practicó
    multiplicaciones, así que cada pareja (a, b) es un
    ejercicio nuevo aunque los factores sueltos ya salieran
    en sumas o restas. La ceguera del examen es por pareja
    (ver _pares_entrenados en aprendizaje.py), no por número:
    los 90 números de 2 cifras ya salieron todos en episodios,
    y filtrar por número dejaría 0 filas. Solo se evita
    repetir la misma pareja dos veces."""
    rnd = random.Random(semilla)
    filas = []
    usados = set()
    intentos = 0
    while len(filas) < n and intentos < n * 200:
        intentos += 1
        a = rnd.randint(10, 99)
        b = rnd.randint(10, 99)
        clave = a * b
        if (a, b) in usados:
            continue
        usados.add((a, b))
        filas.append({
            "instruccion": ("Eres un bebé IA que está aprendiendo "
                            "a multiplicar por columnas. No adivines."),
            "pregunta": f"¿cuánto es {a}x{b}?",
            "procedimiento": pasos_multiplicar(a, b),
            "respuesta": str(clave),
        })
    if len(filas) < n:
        raise ValueError(f"Solo salieron {len(filas)} filas.")
    return filas


def verificar(filas: list) -> dict:
    """Cada fila: a×b == clave, los parciales suman la clave
    y los pasos de suma reconstruyen la clave."""
    max_caracteres = 0
    for fila in filas:
        m = re.search(r"(\d+)x(\d+)", fila["pregunta"])
        assert m, fila["pregunta"]
        a, b = int(m.group(1)), int(m.group(2))
        clave = int(fila["respuesta"])
        assert a * b == clave, (fila, a, b, clave)
        parciales = [int(x) for x in
                     re.findall(r"Multiplico \d+ por \d+(?: decena| centena)?: (\d+)\.",
                                " ".join(fila["procedimiento"]))]
        assert len(parciales) == len(str(b)), (fila, parciales)
        assert sum(parciales) == clave, (fila, parciales)
        reconstruido = 0
        columna = 0
        for paso in fila["procedimiento"]:
            m2 = re.search(r"escribo (\d+)", paso)
            if not m2:
                continue
            reconstruido += int(m2.group(1)) * (10 ** columna)
            columna += 1
        assert reconstruido == clave, (fila, reconstruido)
        texto = (f"{fila['pregunta']} "
                 f"{' '.join(fila['procedimiento'])} "
                 f"Respuesta: {fila['respuesta']}")
        max_caracteres = max(max_caracteres, len(texto))
    return {"filas": len(filas), "max_caracteres_texto": max_caracteres}


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--auto-prueba":
        return _auto_prueba()
    if ARCHIVO.exists():
        print(f"Ya existe {ARCHIVO}: no se sobrescribe. Bórralo "
              "a mano si quieres regenerar los datos.")
        return 1
    filas = generar()
    resultado = verificar(filas)
    with ARCHIVO.open("w", encoding="utf-8") as f:
        for fila in filas:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"Filas: {resultado['filas']}.")
    print(f"Texto de entrenamiento más largo: "
          f"{resultado['max_caracteres_texto']} caracteres.")
    print("Ejemplo:")
    print(f"  {filas[0]['pregunta']} "
          f"{' '.join(filas[0]['procedimiento'])} "
          f"Respuesta: {filas[0]['respuesta']}")
    print("Ahora entrena: "
          ".venv-entrenar/bin/python entrenar_lora.py multiplicar")
    return 0


def _auto_prueba() -> int:
    filas = generar(n=20, semilla=11)
    resultado = verificar(filas)
    assert resultado["filas"] == 20
    for fila in filas[:3]:
        print(f"  {fila['pregunta']} "
              f"{' '.join(fila['procedimiento'])} "
              f"Respuesta: {fila['respuesta']}")
    print(f"Auto-prueba: {resultado['filas']}/20 filas con pasos "
          "reales y respuestas correctas. OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
