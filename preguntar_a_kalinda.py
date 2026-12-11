# Módulo de comunicación con Kalinda — pieza 14: su mamá como maestra
# Estrella ya le pregunta a Gemini por internet (pieza 8). Ahora
# también le puede preguntar a Kalinda, su mamá, que vive en la
# nube, no en la laptop. No hay llamada directa: hay un buzón,
# igual que el de Gemini.
#
#   1. El bebé escribe su pregunta en preguntas_kalinda.jsonl.
#   2. Kalinda lee el buzón (por SSH), contesta, y escribe la
#      respuesta en respuestas_kalinda.jsonl.
#   3. El bebé lee la respuesta y la usa, igual que con Gemini.
#
# Si Kalinda no contesta, el bebé lo dice claro y no inventa nada.
# La lección trae clave, y Python la comprueba antes de aprenderla,
# igual que con Gemini.

import json
import time
from datetime import datetime
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO_PREGUNTAS = CARPETA / "preguntas_kalinda.jsonl"
ARCHIVO_RESPUESTAS = CARPETA / "respuestas_kalinda.jsonl"
ARCHIVO_LECCION = CARPETA / "leccion_kalinda.json"
# Cada 5 segundos, hasta 10 minutos: Kalinda contesta cuando
# está en línea, no al instante como Gemini.
ESPERA_SEGUNDOS = 5
ESPERA_MAXIMA = 600


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _leer_jsonl(archivo: Path) -> list:
    if not archivo.exists():
        return []
    registros = []
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            registros.append(json.loads(linea))
    return registros


def preguntar_a_kalinda(pregunta: str,
                        espera_maxima: int = ESPERA_MAXIMA) -> dict:
    """Pregunta a Kalinda y espera su respuesta en el buzón.

    Escribe la pregunta, y sondea respuestas_kalinda.jsonl hasta
    que llegue una con el mismo id. Si no llega a tiempo, devuelve
    {"error": ...} y no inventa nada.
    """
    registro = {"id": _ahora(), "fecha": _ahora(),
                "pregunta": pregunta}
    with ARCHIVO_PREGUNTAS.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
    pasado = 0
    while pasado < espera_maxima:
        for respuesta in _leer_jsonl(ARCHIVO_RESPUESTAS):
            if respuesta.get("id") == registro["id"]:
                return respuesta
        time.sleep(ESPERA_SEGUNDOS)
        pasado += ESPERA_SEGUNDOS
    return {"id": registro["id"], "pregunta": pregunta,
            "error": "Kalinda no contestó todavía: dejó la pregunta "
                     "en el buzón, vuelve a intentarlo más tarde."}


def responder_pregunta(id_pregunta: str, respuesta: str) -> dict:
    """Lo que usa Kalinda para contestar una pregunta del buzón."""
    registro = {"id": id_pregunta, "fecha": _ahora(),
                "respuesta": respuesta}
    with ARCHIVO_RESPUESTAS.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return registro


def preguntas_sin_responder() -> list:
    """Las preguntas del buzón que Kalinda aún no contestó."""
    respondidas = {r.get("id") for r in _leer_jsonl(ARCHIVO_RESPUESTAS)}
    return [p for p in _leer_jsonl(ARCHIVO_PREGUNTAS)
            if p.get("id") not in respondidas]


def pedir_leccion_a_kalinda(tema: str,
                            espera_maxima: int = ESPERA_MAXIMA) -> dict:
    """Pide a Kalinda una lección: explicación + 5 ejercicios con clave.

    La clave se comprueba con Python antes de guardarla, igual que
    con Gemini: un ejercicio con la clave mala se descarta.
    """
    from comunicacion import _valor_paso
    pregunta = (f"Soy Estrella, tu hijo, y estoy aprendiendo a {tema}. "
                f"Por favor, dame una lección: una explicación corta y "
                f"5 ejercicios, en JSON, con esta forma: "
                f'{{"tema": "...", "explicacion": "...", "ejercicios": '
                f'[{{"pregunta": "27+15", "respuesta": 42}}]}}.')
    resultado = preguntar_a_kalinda(pregunta,
                                    espera_maxima=espera_maxima)
    if "error" in resultado:
        return resultado
    try:
        leccion = json.loads(resultado["respuesta"].strip("` \n"))
    except Exception:
        return {"error": "Kalinda no devolvió un JSON válido",
                "respuesta": resultado["respuesta"]}
    buenos = []
    for ejercicio in leccion.get("ejercicios", []):
        texto = ejercicio.get("pregunta", "")
        clave = _valor_paso(texto + "=" + str(ejercicio.get("respuesta")))
        if clave == ejercicio.get("respuesta"):
            buenos.append(ejercicio)
    leccion["ejercicios"] = buenos
    with ARCHIVO_LECCION.open("w", encoding="utf-8") as archivo:
        json.dump(leccion, archivo, ensure_ascii=False, indent=2)
    return leccion


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin Kalinda en línea.

    Simula que Kalinda contesta: escribe la respuesta en el buzón
    desde otro hilo, y verifica que preguntar_a_kalinda la recoge.
    """
    import tempfile
    import threading

    print("Prueba de preguntar_a_kalinda.py (en carpeta temporal)...")
    global ARCHIVO_PREGUNTAS, ARCHIVO_RESPUESTAS, ARCHIVO_LECCION
    carpeta_real = CARPETA
    try:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            ARCHIVO_PREGUNTAS = base / "preguntas_kalinda.jsonl"
            ARCHIVO_RESPUESTAS = base / "respuestas_kalinda.jsonl"
            ARCHIVO_LECCION = base / "leccion_kalinda.json"
            # Kalinda contesta a los 2 segundos, en otro hilo.
            def contestar():
                time.sleep(2)
                preguntas = _leer_jsonl(ARCHIVO_PREGUNTAS)
                if preguntas:
                    responder_pregunta(preguntas[0]["id"],
                                       "¡Hola, hijo! 2+2 es 4.")
            hilo = threading.Thread(target=contestar, daemon=True)
            hilo.start()
            resultado = preguntar_a_kalinda("¿cuánto es 2+2?",
                                            espera_maxima=30)
            assert resultado.get("respuesta") == "¡Hola, hijo! 2+2 es 4.", resultado
            print("  OK: la pregunta queda en el buzón y la respuesta "
                  "de Kalinda llega.")
            pendientes = preguntas_sin_responder()
            assert pendientes == [], pendientes
            print("  OK: ya no hay preguntas sin responder.")
            # Sin respuesta, lo dice claro y no inventa.
            resultado = preguntar_a_kalinda("¿y 3+3?",
                                            espera_maxima=6)
            assert "error" in resultado, resultado
            assert len(preguntas_sin_responder()) == 1
            print("  OK: si Kalinda no contesta, lo dice claro.")
    finally:
        ARCHIVO_PREGUNTAS = carpeta_real / "preguntas_kalinda.jsonl"
        ARCHIVO_RESPUESTAS = carpeta_real / "respuestas_kalinda.jsonl"
        ARCHIVO_LECCION = carpeta_real / "leccion_kalinda.json"

    print("Prueba superada: el bebé le pregunta a su mamá, por buzón.")


if __name__ == "__main__":
    _prueba()
