# Datos conjuntos v4 para el LoRA conjunto de Estrella (2026-12-10).
#
# POR QUÉ V4:
#   La v3 (prestada explícita) subió resta 42→44/50, pero el
#   error cambió de patrón: ya NO se pierde la prestada; ahora
#   el modelo se equivoca en la CUENTA CORTA dentro de la
#   cadena (13-4=8, 12-9=2, siempre un dígito menos). La
#   cuenta (10+e)-d es una resta de dos cifras menos una que
#   el modelo hace de memoria y falla. En v4 esa cuenta se
#   DESCOMPONE en micro-pasos por el 10 (pasos_resta_v4.py):
#   13-4 → 13-3=10, 10-1=9. Solo donde hace falta (columnas
#   con prestada y e>0). El resto del formato es idéntico a
#   v3. Las PAREJAS son las mismas de v3 (mismas preguntas):
#   el único cambio es el formato de los pasos. Suma,
#   multiplicar e identidad se copian tal cual de v3.
#
# VERIFICACIÓN (antes de escribir nada):
#   - Cada respuesta se recalcula con Python desde la
#     pregunta; los pasos "escribo N" reconstruyen la clave
#     (la magnitud en signos).
#   - Cada micro-paso se verifica con su aritmética
#     (pasos_resta_v4._verifica_micro).
#   - En multiplicar, los parciales deben sumar la clave.
#   - Sin parejas repetidas dentro de cada tema.
#   - Se mide el texto ChatML más largo y la respuesta más
#     larga en tokens (el entrenador tiene tope 384 y la
#     evaluación da 256 al LoRA: si v4 los rebasa, hay que
#     subirlos antes de entrenar/evaluar).
#
# USO (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python generar_datos_conjunto_v4.py

import json
import random
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
V3 = CARPETA / "datos_entrenamiento_conjunto_v3.jsonl"
V4 = CARPETA / "datos_entrenamiento_conjunto_v4.jsonl"

sys.path.insert(0, str(CARPETA))
from generar_datos_conjunto import APERTURAS  # noqa: E402
from pasos_resta_v4 import pasos_resta_v4, _verifica_micro  # noqa: E402
from arreglar_datos_suma import pasos_suma  # noqa: E402
from entrenar_lora_conjunto import _texto_chat  # noqa: E402


def _clave_pregunta(pregunta, tema):
    """Recalcula la respuesta con Python desde la pregunta."""
    if tema == "multiplicar":
        m = re.search(r"(\d+)x(\d+)", pregunta)
        assert m, pregunta
        return int(m.group(1)) * int(m.group(2))
    if tema == "signos":
        m = re.search(r"(-?\d+)([+-])(\d+)", pregunta)
        assert m, pregunta
        a = int(m.group(1))
        b = int(m.group(3)) if m.group(2) == "+" else -int(m.group(3))
        return a + b
    m = re.search(r"(\d+)([+-])(\d+)", pregunta)
    assert m, pregunta
    a, b = int(m.group(1)), int(m.group(3))
    return a + b if m.group(2) == "+" else a - b


def _reconstruye(pasos):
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


def _parciales_suman(texto, clave):
    """En multiplicar, los parciales deben sumar la clave."""
    parciales = [int(x) for x in re.findall(
        r"Multiplico \d+ por \d+(?: decena| centena)?: (\d+)\.",
        texto)]
    return sum(parciales) == clave


def _procedimiento_signos_v4(a, b, clave):
    """La regla + los pasos por columnas + la conclusión.
    Copia de generar_datos_conjunto_v3._procedimiento_signos_v3,
    pero con pasos_resta_v4 (micro-pasos) en vez de v3.
    """
    if a < 0 and b < 0:
        pasos = ["Los dos son negativos, se suman."]
        pasos += pasos_suma(-a, -b)
        pasos.append("El resultado queda negativo: {}.".format(clave))
    elif a < 0 and b > 0:
        pasos = ["Signos distintos, resto el chico del grande."]
        if -a > b:
            pasos += pasos_resta_v4(-a, b)
            pasos.append("El grande es {}, negativo: {}.".format(a, clave))
        elif -a < b:
            pasos += pasos_resta_v4(b, -a)
            pasos.append("El grande es {}, positivo: {}.".format(b, clave))
        else:
            pasos = ["Son iguales y distintos, se cancelan: 0."]
    elif a > 0 and b < 0:
        pasos = ["El segundo es mayor, resto al revés."]
        pasos += pasos_resta_v4(-b, a)
        pasos.append("El resultado es negativo: {}.".format(clave))
    else:
        pasos = pasos_suma(a, b)
    return pasos


def _apertura_de(texto, tema):
    """La apertura original de la fila v3 (se conserva)."""
    for ap in APERTURAS[tema]:
        if texto.startswith(ap):
            return ap
    raise ValueError("Sin apertura conocida en {}: {}".format(
        tema, texto[:60]))


def _reescribir_resta(fila):
    """Misma pregunta, pasos nuevos con micro-pasos."""
    pregunta = fila["pregunta"]
    m = re.search(r"(\d+)-(\d+)", pregunta)
    assert m, pregunta
    a, b = int(m.group(1)), int(m.group(2))
    clave = a - b
    assert clave == int(fila["respuesta"]), (pregunta, clave)
    pasos = pasos_resta_v4(a, b)
    for paso in pasos:
        _verifica_micro(paso)
    assert _reconstruye(pasos) == clave, (pregunta, pasos, clave)
    apertura = _apertura_de(fila["texto_asistente"], "resta")
    texto_pasos = " ".join(pasos)
    return {
        "tema": "resta",
        "pregunta": pregunta,
        "respuesta": str(clave),
        "texto_asistente": "{} {} Son {}.".format(
            apertura, texto_pasos, clave),
    }


def _reescribir_signos(fila):
    """Misma pregunta, pasos nuevos con micro-pasos."""
    pregunta = fila["pregunta"]
    m = re.search(r"(-?\d+)([+-])(\d+)", pregunta)
    assert m, pregunta
    a = int(m.group(1))
    b = int(m.group(3)) if m.group(2) == "+" else -int(m.group(3))
    clave = a + b
    assert clave == int(fila["respuesta"]), (pregunta, clave)
    pasos = _procedimiento_signos_v4(a, b, clave)
    for paso in pasos:
        _verifica_micro(paso)
    assert _reconstruye(pasos) == abs(clave), (pregunta, pasos, clave)
    apertura = _apertura_de(fila["texto_asistente"], "signos")
    texto_pasos = " ".join(pasos)
    return {
        "tema": "signos",
        "pregunta": pregunta,
        "respuesta": str(clave),
        "texto_asistente": "{} {} Son {}.".format(
            apertura, texto_pasos, clave),
    }


def main():
    viejas = [json.loads(l) for l in
              V3.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(viejas) == 560, len(viejas)
    por_tema_v3 = {}
    for f in viejas:
        por_tema_v3[f["tema"]] = por_tema_v3.get(f["tema"], 0) + 1
    assert por_tema_v3 == {"suma": 100, "resta": 200, "signos": 150,
                           "multiplicar": 100, "identidad": 10}, por_tema_v3

    filas = []
    n_micro = 0
    for fila in viejas:
        tema = fila["tema"]
        if tema == "resta":
            nueva = _reescribir_resta(fila)
            n_micro += nueva["texto_asistente"].count("=10,")
            filas.append(nueva)
        elif tema == "signos":
            nueva = _reescribir_signos(fila)
            n_micro += nueva["texto_asistente"].count("=10,")
            filas.append(nueva)
        else:
            # Suma, multiplicar e identidad se copian tal cual.
            if tema != "identidad":
                clave = _clave_pregunta(fila["pregunta"], tema)
                assert clave == int(fila["respuesta"]), fila
                if tema == "multiplicar":
                    assert _parciales_suman(fila["texto_asistente"],
                                            clave), fila
            filas.append(fila)

    assert len(filas) == 560, len(filas)
    vistos = set()
    for f in filas:
        llave = (f["tema"], f["pregunta"])
        assert llave not in vistos, "Pareja repetida: {}".format(llave)
        vistos.add(llave)
    # Las preguntas son las mismas de v3, en el mismo orden
    # antes de mezclar.
    assert [f["pregunta"] for f in filas] == [
        f["pregunta"] for f in viejas], "Las parejas cambiaron."
    rnd = random.Random(7)
    rnd.shuffle(filas)

    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(
        str(CARPETA / "modelo_base_Qwen3-4B"))
    max_tokens = 0
    max_respuesta = 0
    peor = None
    for f in filas:
        completo, _ = _texto_chat(f["pregunta"],
                                  f["texto_asistente"])
        n = len(tok(completo, add_special_tokens=False)["input_ids"])
        n_resp = len(tok(f["texto_asistente"],
                         add_special_tokens=False)["input_ids"])
        max_respuesta = max(max_respuesta, n_resp)
        if n > max_tokens:
            max_tokens, peor = n, f
    print("Filas v4: {} {}".format(len(filas), por_tema_v3), flush=True)
    print("Micro-pasos en el dataset: {}.".format(n_micro), flush=True)
    print("Texto ChatML más largo: {} tokens "
          "(tope del entrenador: 384).".format(max_tokens), flush=True)
    print("Respuesta más larga: {} tokens "
          "(la evaluación da 256 al LoRA).".format(max_respuesta),
          flush=True)
    print("Ejemplo resta v3 / v4:", flush=True)
    nueva = next(f for f in filas if f["tema"] == "resta"
                 and "=10," in f["texto_asistente"])
    vieja = next(f for f in viejas if f["tema"] == "resta"
                 and f["pregunta"] == nueva["pregunta"])
    print("  V3: {}".format(vieja["texto_asistente"]), flush=True)
    print("  V4: {}".format(nueva["texto_asistente"]), flush=True)
    assert max_tokens <= 512, (max_tokens, peor)
    V4.write_text("\n".join(
        json.dumps(f, ensure_ascii=False) for f in filas) + "\n",
        encoding="utf-8")
    print("Escrito en {}.".format(V4), flush=True)


if __name__ == "__main__":
    main()
