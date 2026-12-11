# Verificación de lora_suma_eos por el camino ENRUTADO.
# Mismo procedimiento que la Pieza 18 (verificar_enrutado.py),
# pero solo para suma, apuntando al adaptador NUEVO sin tocar
# adaptadores.json: el registro solo cambia si el nuevo pasa.
#
# USO (en WSL2, en la carpeta Lira 2.0):
#   nohup .venv-entrenar/bin/python verificar_suma_eos.py \
#       > verificar_suma_eos.log 2>&1 &
#   Guarda verificar_suma_eos.json.

import json
import re
import sys
import time
from pathlib import Path

CARPETA = Path(__file__).parent

sys.path.insert(0, str(CARPETA))
from aprendizaje import (  # noqa: E402
    _numeros_entrenados, _numeros_vistos, examen_ciego,
    generar_ejercicios)
from enrutador import Enrutador  # noqa: E402


def _ultimo_numero(texto: str):
    numeros = re.findall(r"-?\d+", str(texto))
    try:
        return int(numeros[-1]) if numeros else None
    except ValueError:
        return None


def main() -> None:
    enrutador = Enrutador(carpeta=CARPETA)
    # Apunta suma al adaptador NUEVO sin tocar el registro en disco.
    enrutador.registro["suma"] = {
        "carpeta": "lora_suma_eos", "aceptado": True}
    resultados = {"adaptador": "lora_suma_eos"}

    print("=== SUMA EOS: EXAMEN CIEGO POR EL CAMINO ENRUTADO ===",
          flush=True)
    inicio = time.time()
    r = examen_ciego("suma", carpeta=CARPETA,
                     responder=enrutador.respondedor_examen("suma"))
    r["segundos"] = round(time.time() - inicio, 1)
    resultados["examen"] = r
    print(f"  Enrutado suma (eos): {r['aciertos']}/{r['total']} "
          f"| Pasa: {r['pasa']} | {r['segundos']} s", flush=True)
    for fallo in r.get("fallos", [])[:5]:
        print(f"    fallo: {fallo}", flush=True)

    print("=== PRÁCTICA A MANO POR EL ENRUTADOR (5 frescos) ===",
          flush=True)
    vistos = _numeros_vistos(CARPETA) | _numeros_entrenados("suma", CARPETA)
    ejercicios = generar_ejercicios(
        "suma", n=5, numeros_vistos=vistos, semilla=777)
    detalle = []
    bien = 0
    silencios = 0
    for a, b, esperado in ejercicios:
        pregunta = f"¿cuánto es {a}+{b}?"
        inicio = time.time()
        texto = enrutador.responder("suma", pregunta)
        segundos = round(time.time() - inicio, 1)
        respuesta = _ultimo_numero(texto)
        if not texto:
            silencios += 1
        if respuesta == esperado:
            bien += 1
        detalle.append({"ejercicio": pregunta, "esperado": esperado,
                        "dijo": respuesta, "segundos": segundos,
                        "respuesta_cruda": texto})
        print(f"  [suma] {pregunta} -> {respuesta} "
              f"(esperado {esperado}) en {segundos} s", flush=True)
        print(f"    cruda: {texto[:400]}", flush=True)
    resultados["practica"] = {
        "bien": bien, "total": len(ejercicios),
        "silencios": silencios, "detalle": detalle}
    print(f"  Práctica suma: {bien}/{len(ejercicios)} bien, "
          f"{silencios} silencios", flush=True)

    resultados["tiempos"] = enrutador.tiempos
    salida = CARPETA / "verificar_suma_eos.json"
    salida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print(f"Resultados guardados en {salida}.", flush=True)


if __name__ == "__main__":
    main()
