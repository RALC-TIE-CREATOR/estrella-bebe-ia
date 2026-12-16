# Generar los datos de entrenamiento LoRA para división con resto
# (2026-12-16). Quinto adaptador dedicado de Estrella.
#
# QUÉ HACE:
#   Escribe datos_entrenamiento_dividir_con_resto.jsonl con 100
#   filas: dividendo de 2 cifras (10..99), divisor de una
#   (2..9), división no exacta. Cada fila lleva la división
#   larga por columnas de aprendizaje.py: decenas, resto
#   parcial, bajar unidades, número junto, resto final y
#   cierre «Respuesta: cociente N, resto R». La semilla es 7,
#   como suma, resta, signos y multiplicar. La ceguera del
#   examen es por pareja (a, b), no por número suelto.
#
# CÓMO SE USA (en la carpeta Lira 2.0, en WSL2):
#   .venv-entrenar/bin/python generar_datos_dividir_con_resto.py
#   Después, entrenar:
#   .venv-entrenar/bin/python entrenar_lora.py dividir_con_resto
#
# PRUEBA (sin tocar ningún archivo del bebé):
#   python3 generar_datos_dividir_con_resto.py --auto-prueba

import json
import random
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO = CARPETA / "datos_entrenamiento_dividir_con_resto.jsonl"
sys.path.insert(0, str(CARPETA))
from aprendizaje import (  # noqa: E402
    extraer_cociente_resto, pasos_dividir_con_resto)


def generar(n: int = 100, semilla: int = 7) -> list:
    """100 filas verificadas, sin parejas repetidas ni exactas."""
    rnd = random.Random(semilla)
    filas = []
    usados = set()
    intentos = 0
    while len(filas) < n and intentos < n * 200:
        intentos += 1
        a = rnd.randint(10, 99)
        b = rnd.randint(2, 9)
        cociente, resto = divmod(a, b)
        if resto == 0 or (a, b) in usados:
            continue
        usados.add((a, b))
        filas.append({
            "instruccion": ("Eres un bebé IA que está aprendiendo "
                            "a dividir con resto. No adivines."),
            "pregunta": f"¿cuánto es {a}/{b} con resto?",
            "procedimiento": pasos_dividir_con_resto(a, b),
            "respuesta": f"cociente {cociente}, resto {resto}",
        })
    if len(filas) < n:
        raise ValueError(f"Solo salieron {len(filas)} filas.")
    return filas


def verificar(filas: list) -> dict:
    """Clave, pasos y cierre cuadran en cada fila."""
    max_caracteres = 0
    pares = set()
    for fila in filas:
        m = re.search(r"(\d+)/(\d+)", fila["pregunta"])
        assert m, fila["pregunta"]
        a, b = int(m.group(1)), int(m.group(2))
        assert (a, b) not in pares, (a, b)
        pares.add((a, b))
        cociente, resto = divmod(a, b)
        assert resto != 0 and 0 < resto < b
        assert a == b * cociente + resto
        assert extraer_cociente_resto(fila["respuesta"]) == (
            cociente, resto), fila
        assert fila["procedimiento"] == pasos_dividir_con_resto(a, b)
        digitos = [int(x) for x in re.findall(
            r"escribo (\d+)", " ".join(fila["procedimiento"]))]
        assert len(digitos) == 2, fila
        assert digitos[0] * 10 + digitos[1] == cociente, fila
        texto = (f"{fila['pregunta']} "
                 f"{' '.join(fila['procedimiento'])} "
                 f"Respuesta: {fila['respuesta']}")
        max_caracteres = max(max_caracteres, len(texto))
    return {"filas": len(filas),
            "parejas_unicas": len(pares),
            "max_caracteres_texto": max_caracteres}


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
    print(f"Filas: {resultado['filas']} "
          f"({resultado['parejas_unicas']} parejas únicas).")
    print(f"Texto de entrenamiento más largo: "
          f"{resultado['max_caracteres_texto']} caracteres.")
    print("Ejemplo:")
    print(f"  {filas[0]['pregunta']} "
          f"{' '.join(filas[0]['procedimiento'])} "
          f"Respuesta: {filas[0]['respuesta']}")
    print("Ahora entrena: .venv-entrenar/bin/python "
          "entrenar_lora.py dividir_con_resto")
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
          "reales y cociente/resto correctos. OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
