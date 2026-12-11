# Medición justa de la base cruda en resta — 2026-12-07
#
# PREGUNTA: ¿ese 5/50 de la base cruda era real, o solo
# artefacto del examen viejo?
#
# El examen viejo califica por el ÚLTIMO número de la
# respuesta (aprendizaje.examen_ciego). Sin EOS, el modelo
# responde bien y luego divaga o repite, y el último número
# sale de la divagación. El LoRA con EOS ya no divaga, por
# eso sacó 49/50; la base cruda, medida con el examen viejo,
# pudo haber salido castigada por lo mismo.
#
# ESTE SCRIPT mide la base cruda con el examen ARREGLADO:
#   - Las mismas 50 preguntas ciegas (semilla 12345, sin
#     números entrenados) que usa examen_ciego.
#   - El mismo respondedor crudo (_responder_con_base).
#   - Calificación por el PRIMER número de la respuesta:
#     lo que el modelo dice primero es su respuesta; lo que
#     divague después ya no cuenta.
#   - También reporta la nota por último número, para ver
#     cuánto cambia el arreglo.
#
# No entrena nada, no toca ningún archivo del proyecto,
# solo lee. Salida: medir_base_arreglado.log y .json.
import json
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
sys.path.insert(0, str(CARPETA))

import aprendizaje as A
import entrenar_lora as E

TEMA = "resta"


def main() -> None:
    base = CARPETA
    vistos = A._numeros_vistos(base) | A._numeros_entrenados(TEMA, base)
    ejercicios = A.generar_ejercicios(
        TEMA, n=A.EXAMEN_N, numeros_vistos=vistos,
        semilla=A.SEMILLA_EXAMEN)
    print(f"Preguntas: {len(ejercicios)} (semilla examen "
          f"{A.SEMILLA_EXAMEN}).", flush=True)
    responder = E._responder_con_base()
    operador = "-" if "resta" in TEMA else "+"
    bien_primero = 0
    bien_ultimo = 0
    fallos_primero = []
    for a, b, esperado in ejercicios:
        texto = responder(f"¿cuánto es {a}{operador}{b}?")
        numeros = re.findall(r"-?\d+", str(texto))
        primero = int(numeros[0]) if numeros else None
        ultimo = int(numeros[-1]) if numeros else None
        if primero == esperado:
            bien_primero += 1
        else:
            fallos_primero.append({
                "ejercicio": f"{a}{operador}{b}",
                "esperado": esperado, "dijo_primero": primero,
                "texto": str(texto)[:200]})
        if ultimo == esperado:
            bien_ultimo += 1
    resultado = {
        "tema": TEMA,
        "total": len(ejercicios),
        "base_primero": bien_primero,
        "base_ultimo": bien_ultimo,
        "minimo": A.EXAMEN_MINIMO,
        "fallos_primero": fallos_primero,
    }
    (CARPETA / "medir_base_arreglado.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"Base cruda (primer número): {bien_primero}/"
          f"{len(ejercicios)} (mínimo {A.EXAMEN_MINIMO}).",
          flush=True)
    print(f"Base cruda (último número): {bien_ultimo}/"
          f"{len(ejercicios)}.", flush=True)
    print("MEDICION-TERMINADA", flush=True)


if __name__ == "__main__":
    main()
