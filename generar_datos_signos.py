# Generar los datos de entrenamiento LoRA para ley de los signos
# (2026-12-08). El bebé practica la regla a mano pero se atasca:
# en el primer intento repite el ejercicio, y en 3 cifras le
# sobran cientos. El LoRA le mete la regla y las columnas en
# el cerebro, como se hizo con suma (50/50) y resta (49/50).
#
# QUÉ HACE:
#   Escribe datos_entrenamiento_signos.jsonl con 100 filas,
#   25 de cada forma: "-A-B", "-A+B", "A-B" con resultado
#   negativo, "A+B". Cada fila lleva el procedimiento REAL:
#   la frase de la regla, los pasos por columnas calculados
#   por Python (reutiliza pasos_suma / pasos_resta de los
#   arregladores de suma y resta) y la conclusión con el signo.
#   Verifica que a+b == clave en cada fila y que los pasos
#   reconstruyen la magnitud; si una fila no cuadra, no
#   escribe nada. La semilla es 7, como suma y resta, y no
#   repite números que el bebé ya vio en episodios.jsonl.
#
# CÓMO SE USA (en la carpeta Lira 2.0, en WSL2):
#   .venv-entrenar/bin/python generar_datos_signos.py
#   Después, entrenar:
#   .venv-entrenar/bin/python entrenar_lora.py signos
#
# PRUEBA (sin tocar ningún archivo del bebé):
#   python3 generar_datos_signos.py --auto-prueba

import json
import random
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO = CARPETA / "datos_entrenamiento_signos.jsonl"

FORMAS = ["neg_menos", "neg_mas", "pos_menos_neg", "pos_mas"]


def _texto_ejercicio(a: int, b: int) -> str:
    """El ejercicio como se pregunta en el examen: el operador
    sale del signo de b. -38-17, -38+17, 38-17, 38+17."""
    op = "+" if b >= 0 else "-"
    return f"{a}{op}{abs(b)}"


def _procedimiento(a: int, b: int, clave: int) -> list:
    """La regla + los pasos por columnas + la conclusión."""
    from arreglar_datos_suma import pasos_suma
    from arreglar_datos_resta import pasos_resta
    if a < 0 and b < 0:
        pasos = ["Los dos son negativos, se suman."]
        pasos += pasos_suma(-a, -b)
        pasos.append(f"El resultado queda negativo: {clave}.")
    elif a < 0 and b > 0:
        pasos = ["Signos distintos, resto el chico del grande."]
        if -a > b:
            pasos += pasos_resta(-a, b)
            pasos.append(f"El grande es {a}, negativo: {clave}.")
        elif -a < b:
            pasos += pasos_resta(b, -a)
            pasos.append(f"El grande es {b}, positivo: {clave}.")
        else:
            pasos = ["Son iguales y distintos, se cancelan: 0."]
    elif a > 0 and b < 0:
        pasos = ["El segundo es mayor, resto al revés."]
        pasos += pasos_resta(-b, a)
        pasos.append(f"El resultado es negativo: {clave}.")
    else:
        pasos = pasos_suma(a, b)
    return pasos


def generar(n: int = 100, semilla: int = 7) -> list:
    """100 filas con clave de Python. No repite números vistos
    en episodios.jsonl (si se puede leer)."""
    try:
        from aprendizaje import _numeros_vistos
        vistos = _numeros_vistos(CARPETA)
    except Exception:
        vistos = set()
    rnd = random.Random(semilla)
    filas = []
    usados = set()
    intentos = 0
    while len(filas) < n and intentos < n * 200:
        intentos += 1
        forma = FORMAS[len(filas) % len(FORMAS)]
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
        clave = a + b
        if forma == "pos_menos_neg" and clave >= 0:
            continue
        if forma == "neg_mas" and clave == 0:
            continue
        if abs(a) in vistos or abs(b) in vistos:
            continue
        if (a, b) in usados:
            continue
        usados.add((a, b))
        ejercicio = _texto_ejercicio(a, b)
        filas.append({
            "instruccion": ("Eres un bebé IA que está aprendiendo "
                            "la ley de los signos. No adivines."),
            "pregunta": f"¿cuánto es {ejercicio}?",
            "procedimiento": _procedimiento(a, b, clave),
            "respuesta": str(clave),
        })
    if len(filas) < n:
        raise ValueError(f"Solo salieron {len(filas)} filas.")
    return filas


def verificar(filas: list) -> dict:
    """Cada fila: a+b == clave y los pasos reconstruyen |clave|."""
    max_caracteres = 0
    for i, fila in enumerate(filas):
        m = re.search(r"(-?\d+)\s*([+-])\s*(-?\d+)",
                      fila["pregunta"])
        assert m, fila["pregunta"]
        a = int(m.group(1))
        b = int(m.group(3)) if m.group(2) == "+" else -int(m.group(3))
        clave = int(fila["respuesta"])
        assert a + b == clave, (fila, a, b, clave)
        reconstruido = 0
        columna = 0
        for paso in fila["procedimiento"]:
            m2 = re.search(r"escribo (\d+)", paso)
            if not m2:
                continue
            reconstruido += int(m2.group(1)) * (10 ** columna)
            columna += 1
        # Los pasos de columna reconstruyen la magnitud; la
        # frase de la regla y la conclusión no llevan "escribo".
        assert reconstruido == abs(clave), (fila, reconstruido)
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
          ".venv-entrenar/bin/python entrenar_lora.py signos")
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
