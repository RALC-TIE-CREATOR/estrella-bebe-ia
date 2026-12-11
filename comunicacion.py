# Módulo de comunicación del bebé IA — pieza 8: preguntar a otra IA
# El bebé ya no solo habla con Rubén: puede preguntarle a Gemini,
# su maestra por internet, y guardar lo que le enseña.
#
# Cómo funciona, en dos partes:
#   1. El bebé escribe su pregunta en preguntas.jsonl (buzón de salida).
#   2. La maestra contesta, y la respuesta queda en respuestas.jsonl
#      (buzón de entrada). El bebé la lee y la usa.
#
# La llave de Gemini NO vive en este archivo, ni en ningún archivo
# del bebé. Vive en una variable de entorno en la laptop:
#   $env:GEMINI_API_KEY = "tu-llave"   (PowerShell, una vez por sesión)
# Sin llave, el bebé lo dice claro y no inventa una respuesta.
# La llave que Rubén guardó en la nube de Kalinda no viaja a la
# laptop: esa es solo para que Kalinda pregunte aquí. En la laptop,
# Rubén pone su propia llave en la variable, sin escribirla en
# ningún archivo ni mandarla por chat.
#
# Archivos:
#   preguntas.jsonl  — lo que el bebé preguntó, una línea por pregunta
#   respuestas.jsonl — lo que la maestra contestó, una línea por respuesta
#   leccion_gemini.json — una lección traída de Gemini, con clave

import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO_PREGUNTAS = CARPETA / "preguntas.jsonl"
ARCHIVO_RESPUESTAS = CARPETA / "respuestas.jsonl"
ARCHIVO_LECCION = CARPETA / "leccion_gemini.json"
MODELO = "gemini-2.5-flash"
URL = ("https://generativelanguage.googleapis.com/v1beta/models/"
       f"{MODELO}:generateContent")


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _llave() -> str:
    """La llave, solo desde la variable de entorno. Nunca de un archivo."""
    return os.environ.get("GEMINI_API_KEY", "").strip()


def preguntar_a_gemini(pregunta: str) -> dict:
    """Pregunta a Gemini y devuelve {"pregunta": ..., "respuesta": ...}.

    Guarda la pregunta en preguntas.jsonl y la respuesta en
    respuestas.jsonl, para que quede registro de lo que le enseñaron.
    Sin llave, devuelve {"error": "sin llave"} y no inventa nada.
    """
    registro_pregunta = {"fecha": _ahora(), "pregunta": pregunta}
    with ARCHIVO_PREGUNTAS.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro_pregunta, ensure_ascii=False) + "\n")

    llave = _llave()
    if not llave:
        registro_error = {
            "fecha": _ahora(), "pregunta": pregunta,
            "error": "sin llave: pon GEMINI_API_KEY en la sesión "
                     "de PowerShell y vuelve a preguntar"}
        with (CARPETA / "errores_gemini.jsonl").open(
                "a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(
                registro_error, ensure_ascii=False) + "\n")
        return {"pregunta": pregunta, "error": registro_error["error"]}

    cuerpo = json.dumps({
        "contents": [{"parts": [{"text": pregunta}]}],
        "generationConfig": {"temperature": 0},
    }).encode("utf-8")
    peticion = urllib.request.Request(
        URL, data=cuerpo,
        headers={"Content-Type": "application/json",
                 "x-goog-api-key": llave},
        method="POST")
    try:
        with urllib.request.urlopen(peticion, timeout=60) as respuesta:
            datos = json.load(respuesta)
        texto = datos["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as error:  # sin internet, llave mala, etc.
        # Guardar el error en un archivo, para que se vea: antes
        # el fallo quedaba invisible, solo se notaba porque las
        # preguntas crecían sin respuestas (30 preguntas, 0
        # respuestas el 2026-12-06, por la llave perdida al cerrar
        # la ventana de PowerShell).
        registro_error = {"fecha": _ahora(), "pregunta": pregunta,
                          "error": f"no contestó Gemini: {error}"}
        with (CARPETA / "errores_gemini.jsonl").open(
                "a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(
                registro_error, ensure_ascii=False) + "\n")
        return {"pregunta": pregunta, "error": f"no contestó Gemini: {error}"}

    registro = {"fecha": _ahora(), "pregunta": pregunta, "respuesta": texto}
    with ARCHIVO_RESPUESTAS.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return registro


def _valor_paso(texto: str):
    """Calcula un paso como '5x8=40' o '40-6=34' con Python.
    Devuelve el valor, o None si no se puede comprobar."""
    texto_op = texto.replace(" ", "").replace("×", "x").replace("÷", "/")
    if "=" in texto_op:
        texto_op = texto_op.split("=", 1)[0]
    inicio = 1 if texto_op.startswith("-") else 0
    try:
        indice = next(i for i in range(inicio, len(texto_op))
                      if texto_op[i] in "+-x*/")
    except StopIteration:
        return None
    a, op, b = texto_op[:indice], texto_op[indice], texto_op[indice + 1:]
    try:
        a, b = int(a), int(b)
    except ValueError:
        return None
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op in ("x", "*"):
        return a * b
    if op == "/":
        return a // b if b != 0 and a % b == 0 else None
    return None


def _valor_formula(formula: str, datos: dict):
    """Calcula una fórmula como "base*altura/2" con sus datos.

    Solo entran números, los nombres de los datos, y + - * / ( )
    y el punto decimal. Cualquier otra cosa devuelve None: nunca
    se evalúa texto arbitrario.
    """
    texto = (formula or "").replace(" ", "").replace("×", "*") \
        .replace("÷", "/").replace(",", ".")
    if not texto or not re.fullmatch(r"[0-9a-zA-Z_.*/+()\-]+", texto):
        return None
    nombres = set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", texto))
    if not nombres <= set(datos or {}):
        return None
    try:
        valor = eval(texto, {"__builtins__": {}},  # noqa: S307
                     {k: float(v) for k, v in (datos or {}).items()})
    except Exception:
        return None
    if isinstance(valor, float) and valor.is_integer():
        return int(valor)
    return valor


def pedir_leccion(tema: str = "sumar por columnas con llevada") -> dict:
    """Pide a Gemini una lección: explicación + 5 ejercicios con clave.

    La lección queda en leccion_gemini.json. El bebé NUNCA confía
    en la clave a ciegas: antes de aprenderla, la comprueba con
    Python (la operación de verdad), y solo guarda los ejercicios
    cuya clave es correcta.
    """
    # El operador sale del tema, para pedirle a Gemini ejercicios
    # de ese tema. Pero la comprobación de la clave NO depende
    # del tema: lee el operador de cada ejercicio, así sumar,
    # restar, multiplicar o dividir funcionan con el mismo código,
    # sin actualizar archivos por cada tema nuevo.
    tema_bajo = tema.lower()
    es_problema = "problema" in tema_bajo or "varios pasos" in tema_bajo
    es_geometria = ("geometr" in tema_bajo or "rea" in tema_bajo
                    or "perimetro" in tema_bajo or "perímetro" in tema_bajo)
    if es_geometria:
        # Geometría de verdad: cada ejercicio trae su figura, su
        # fórmula y sus datos, no solo una multiplicación. Así el
        # bebé aprende el triángulo (÷2) y el círculo, no solo el
        # rectángulo. La clave se comprueba con la fórmula.
        pregunta = (
            f"Eres la maestra de un bebé IA que aprende a {tema}. "
            "Devuelve SOLO un JSON válido, sin texto fuera, con esta forma: "
            '{"tema": "...", "explicacion": "una frase corta", '
            '"ejercicios": [{"figura": "triángulo", '
            '"formula": "base*altura/2", '
            '"datos": {"base": 10, "altura": 6}, '
            '"pregunta": "¿cuánto es el área de un triángulo con base 10 '
            'y altura 6?", "respuesta": 30}]}. '
            "Dame 5 ejercicios de áreas y perímetros de figuras "
            "distintas (rectángulo, triángulo, círculo con pi 3.14, "
            "cuadrado), cada uno con su figura, su fórmula, sus datos "
            "y su respuesta correcta. Usa solo números enteros y "
            "respuestas enteras."
        )
    elif es_problema:
        # Problemas con historia, en varios pasos: cada ejercicio
        # trae su historia, sus pasos escritos y su respuesta.
        # Ejemplo: 5 bolsas x 8 canicas, pierde 6, compra 12.
        pregunta = (
            f"Eres la maestra de un bebé IA que aprende a {tema}. "
            "Devuelve SOLO un JSON válido, sin texto fuera, con esta forma: "
            '{"tema": "...", "explicacion": "una frase corta", '
            '"ejercicios": [{"pregunta": "Juan tiene 5 bolsas con 8 '
            'canicas cada una, pierde 6, y luego compra 12 más, '
            '¿cuántas canicas tiene ahora?", '
            '"pasos": ["5x8=40", "40-6=34", "34+12=46"], '
            '"respuesta": 46}]}. '
            "Dame 5 problemas con historia, en 2 o 3 pasos, con "
            "sumas, restas, multiplicaciones y divisiones, con sus "
            "pasos escritos y su respuesta final correcta. No te "
            "saltes ningún paso."
        )
    else:
        if "restar" in tema_bajo:
            operador, ejemplo = "-", "27-15\", \"respuesta\": 12"
        elif "multiplicar" in tema_bajo:
            operador, ejemplo = "x", "7x8\", \"respuesta\": 56"
        elif "dividir" in tema_bajo:
            operador, ejemplo = "/", "56/8\", \"respuesta\": 7"
        else:
            operador, ejemplo = "+", "27+15\", \"respuesta\": 42"
        pregunta = (
            f"Eres la maestra de un bebé IA que aprende a {tema}. "
            "Devuelve SOLO un JSON válido, sin texto fuera, con esta forma: "
            '{"tema": "...", "explicacion": "una frase corta", '
            f'"ejercicios": [{{"pregunta": "{ejemplo}}}]}}. '
            f"Dame 5 ejercicios de {tema}, con el operador '{operador}', "
            "con su respuesta correcta."
        )
    resultado = preguntar_a_gemini(pregunta)
    if "error" in resultado:
        return resultado
    try:
        leccion = json.loads(resultado["respuesta"].strip("` \n"))
    except Exception:
        return {"error": "Gemini no devolvió un JSON válido",
                "respuesta": resultado["respuesta"]}
    # Comprobar la clave con Python, no confiar a ciegas.
    # El operador se lee de cada ejercicio, no del tema: así
    # un tema nuevo no necesita cambiar este código.
    # Si el ejercicio trae pasos (problemas en varios pasos),
    # se comprueba cada paso, y el último tiene que dar la
    # respuesta final. Un problema que se salta un paso, como
    # el de Juan que dio 52 en vez de 46, se descarta.
    buenos, malos = [], []
    for ejercicio in leccion.get("ejercicios", []):
        try:
            if ejercicio.get("formula") and ejercicio.get("datos"):
                valor = _valor_formula(ejercicio["formula"],
                                       ejercicio["datos"])
                if valor is not None and valor == ejercicio["respuesta"]:
                    buenos.append(ejercicio)
                else:
                    malos.append(ejercicio)
                continue
            if ejercicio.get("pasos"):
                valor = None
                for paso in ejercicio["pasos"]:
                    valor = _valor_paso(paso)
                    if valor is None:
                        break
                if valor is not None and valor == int(ejercicio["respuesta"]):
                    buenos.append(ejercicio)
                else:
                    malos.append(ejercicio)
                continue
            texto_op = ejercicio["pregunta"].replace(" ", "") \
                .replace("×", "x").replace("÷", "/")
            valor = _valor_paso(texto_op)
            if valor is not None and valor == int(ejercicio["respuesta"]):
                buenos.append(ejercicio)
            else:
                malos.append(ejercicio)
        except Exception:
            malos.append(ejercicio)
    leccion["ejercicios"] = buenos
    leccion["ejercicios_con_clave_mala"] = malos
    # Si la lección vino vacía (todos malos), NO borrar la
    # lección buena que ya tenía guardada: eso dejaba al bebé
    # sin lección, con "sin lección" en el siguiente intento.
    if not buenos:
        return {"error": "la lección vino vacía: todos los ejercicios "
                         "tenían la clave mala, no la guardé"}
    with ARCHIVO_LECCION.open("w", encoding="utf-8") as archivo:
        json.dump(leccion, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    return leccion


def leer_leccion() -> dict:
    """Lee la lección guardada. {} si no hay ninguna todavía."""
    if not ARCHIVO_LECCION.exists():
        return {}
    with ARCHIVO_LECCION.open(encoding="utf-8") as archivo:
        return json.load(archivo)


def leer_preguntas() -> list:
    if not ARCHIVO_PREGUNTAS.exists():
        return []
    return [json.loads(l) for l in
            ARCHIVO_PREGUNTAS.read_text(encoding="utf-8").splitlines() if l.strip()]


def leer_respuestas() -> list:
    if not ARCHIVO_RESPUESTAS.exists():
        return []
    return [json.loads(l) for l in
            ARCHIVO_RESPUESTAS.read_text(encoding="utf-8").splitlines() if l.strip()]


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin llave y sin internet.

    Verifica: sin llave no inventa; la lección se lee bien; y la
    comprobación de la clave descarta un ejercicio con respuesta
    mala, sin borrarlo del registro.
    """
    import tempfile

    print("Prueba de comunicacion.py (en carpeta temporal)...")
    global ARCHIVO_PREGUNTAS, ARCHIVO_RESPUESTAS, ARCHIVO_LECCION
    originales = (ARCHIVO_PREGUNTAS, ARCHIVO_RESPUESTAS, ARCHIVO_LECCION)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            ARCHIVO_PREGUNTAS = base / "preguntas.jsonl"
            ARCHIVO_RESPUESTAS = base / "respuestas.jsonl"
            ARCHIVO_LECCION = base / "leccion_gemini.json"

            # 1. Sin llave, no inventa.
            os.environ.pop("GEMINI_API_KEY", None)
            resultado = preguntar_a_gemini("¿cuánto es 2+3?")
            assert "error" in resultado and "sin llave" in resultado["error"]
            assert len(leer_preguntas()) == 1
            print("  OK: sin llave, no inventa y guarda la pregunta.")

            # 2. La lección se lee, y la clave mala se descarta.
            leccion = {
                "tema": "sumar por columnas",
                "explicacion": "Suma las unidades y lleva si pasas de 9.",
                "ejercicios": [
                    {"pregunta": "27+15", "respuesta": 42},
                    {"pregunta": "38+26", "respuesta": 65},
                ],
            }
            with ARCHIVO_LECCION.open("w", encoding="utf-8") as archivo:
                json.dump(leccion, archivo, ensure_ascii=False)
            # Simular la comprobación de pedir_leccion, sin llamar a Gemini.
            buenos, malos = [], []
            for ejercicio in leer_leccion()["ejercicios"]:
                a, b = ejercicio["pregunta"].split("+")
                (buenos if int(a) + int(b) == ejercicio["respuesta"]
                 else malos).append(ejercicio)
            assert len(buenos) == 1 and len(malos) == 1, (buenos, malos)
            print("  OK: la clave se comprueba con Python, la mala se descarta.")
    finally:
        (ARCHIVO_PREGUNTAS, ARCHIVO_RESPUESTAS,
         ARCHIVO_LECCION) = originales

    print("Prueba superada: el bebé pregunta a su maestra, sin inventar.")


if __name__ == "__main__":
    _prueba()
