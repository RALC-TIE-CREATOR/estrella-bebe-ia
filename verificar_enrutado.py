# Verificación de la pieza 18: el enrutado por el runtime.
#
# 1. Examen ciego de 50 por tema POR EL CAMINO ENRUTADO (mínimo 45),
#    con una sola instancia del Enrutador (la base se carga una vez y
#    solo cambia el adaptador). Se espera recuperar el nivel dedicado
#    (suma 50, resta 49, signos 49, multiplicar 47).
# 2. Práctica a mano real por el enrutador: 5 ejercicios frescos por
#    tema, con los pasos que escribe el modelo, y la tasa de silencio.
# 3. Tiempos: carga de la base, primera carga de cada adaptador y
#    cambio de adaptador.
#
# USO (en WSL2, en la carpeta Lira 2.0):
#   nohup .venv-entrenar/bin/python verificar_enrutado.py \
#       > verificacion_enrutado.log 2>&1 &
#   Guarda verificacion_enrutado.json.

import json
import re
import sys
import time
from pathlib import Path

CARPETA = Path(__file__).parent
TEMAS = ["suma", "resta", "signos", "multiplicar"]
SEMILLA_PRACTICA = 777

sys.path.insert(0, str(CARPETA))
from aprendizaje import (  # noqa: E402
    _numeros_entrenados, _numeros_vistos, examen_ciego,
    generar_ejercicios)
from enrutador import Enrutador  # noqa: E402


def _pregunta(tema: str, a: int, b: int) -> str:
    if tema == "signos":
        op = "+" if b >= 0 else "-"
        return f"¿cuánto es {a}{op}{abs(b)}?"
    operador = ("x" if "multiplicar" in tema else
                "-" if "resta" in tema else "+")
    return f"¿cuánto es {a}{operador}{b}?"


def _ultimo_numero(texto: str):
    numeros = re.findall(r"-?\d+", str(texto))
    try:
        return int(numeros[-1]) if numeros else None
    except ValueError:
        return None


def main() -> None:
    enrutador = Enrutador(carpeta=CARPETA)
    resultados = {"tiempos": {}, "examenes": {}, "practica": {}}
    contador = {"n": 0}

    def _responder_con_progreso(tema: str):
        base = enrutador.respondedor_examen(tema)

        def _responder(pregunta: str) -> str:
            contador["n"] += 1
            if contador["n"] % 10 == 0:
                print(f"  ... pregunta {contador['n']}/200 "
                      f"(tema {tema})", flush=True)
            return base(pregunta)

        return _responder

    print("=== ENRUTADO: EXAMEN CIEGO POR EL CAMINO ENRUTADO ===",
          flush=True)
    inicio_total = time.time()
    for tema in TEMAS:
        print(f"Examen enrutado: {tema}...", flush=True)
        inicio = time.time()
        r = examen_ciego(tema, carpeta=CARPETA,
                         responder=_responder_con_progreso(tema))
        r["segundos"] = round(time.time() - inicio, 1)
        resultados["examenes"][tema] = r
        print(f"  Enrutado {tema}: {r['aciertos']}/{r['total']} "
              f"| Pasa: {r['pasa']} | {r['segundos']} s", flush=True)
        for fallo in r.get("fallos", [])[:5]:
            print(f"    fallo: {fallo}", flush=True)
    resultados["tiempos"] = enrutador.tiempos
    resultados["tiempos"]["examen_total_s"] = round(
        time.time() - inicio_total, 1)

    print("=== PRÁCTICA A MANO POR EL ENRUTADOR (5 por tema) ===",
          flush=True)
    vistos = _numeros_vistos(CARPETA)
    for tema in TEMAS:
        vistos_tema = vistos | _numeros_entrenados(tema, CARPETA)
        ejercicios = generar_ejercicios(
            tema, n=5, numeros_vistos=vistos_tema, semilla=SEMILLA_PRACTICA)
        detalle = []
        bien = 0
        silencios = 0
        for a, b, esperado in ejercicios:
            pregunta = _pregunta(tema, a, b)
            inicio = time.time()
            texto = enrutador.responder(tema, pregunta)
            segundos = round(time.time() - inicio, 1)
            respuesta = _ultimo_numero(texto)
            if not texto:
                silencios += 1
            if respuesta == esperado:
                bien += 1
            detalle.append({"ejercicio": pregunta, "esperado": esperado,
                            "dijo": respuesta, "segundos": segundos,
                            "respuesta_cruda": texto})
            print(f"  [{tema}] {pregunta} -> {respuesta} "
                  f"(esperado {esperado}) en {segundos} s", flush=True)
            print(f"    cruda: {texto[:400]}", flush=True)
        resultados["practica"][tema] = {
            "bien": bien, "total": len(ejercicios),
            "silencios": silencios, "detalle": detalle}
        print(f"  Práctica {tema}: {bien}/{len(ejercicios)} bien, "
              f"{silencios} silencios", flush=True)

    salida = CARPETA / "verificacion_enrutado.json"
    salida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print(f"Resultados guardados en {salida}.", flush=True)
    print("=== RESUMEN ===", flush=True)
    for tema in TEMAS:
        e = resultados["examenes"][tema]
        p = resultados["practica"][tema]
        print(f"  {tema}: examen {e['aciertos']}/50 "
              f"(pasa: {e['pasa']}) | práctica {p['bien']}/5, "
              f"silencios {p['silencios']}", flush=True)
    print(f"  Tiempos: {resultados['tiempos']}", flush=True)


if __name__ == "__main__":
    main()
