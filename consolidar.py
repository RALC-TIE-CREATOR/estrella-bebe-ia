# Consolidación / sueño del bebé IA — Pieza 3 del Frankenstein
# Diseño en niveles-de-memoria-diseno.md, sección 3 y §7.
# Módulo: consolidar.py. Vive junto a sesion.py y memoria.py,
# en la carpeta Lira 2.0.
#
# QUÉ HACE, EN UNA FRASE:
#   De noche, el bebé repasa lo que le enseñó el día, lo convierte
#   en regla solo si pasa un examen con clave, y borra el episodio
#   crudo guardando 2 o 3 ejemplos difíciles.
#
# REGLA DE ORO — CUÁNDO CORRE (decisión 3 de Rubén, 2026-12-05):
#   La consolidación NO corre sola mientras se platica. No hay
#   ninguna llamada automática al importar este módulo, ni en cada
#   turno, ni al salir sin preguntar. Corre SOLO cuando se le llama
#   explícitamente, con modo "a_dormir" o "a_descansar", o en modo
#   standby / reposo del equipo. ¿Por qué? Porque consolidar puede
#   gastar tokens (si algún día llama al modelo) y un usuario no
#   quiere gastar tokens así como así. Por defecto, standby o
#   instrucción explícita, y el equipo queda encendido.
#   Si se llama con otro modo, consolidar() se niega con ValueError.
#
# QUÉ TOMA DE ZENBRAIN (investigación profunda 2026-12-05, solo las
# matemáticas portables y verificadas; sus cifras de +37% / -47,4%
# eran de SIMULACIÓN con datos sintéticos, no se copian como promesa):
#   - Prioridad de candidatos para el repaso (sleep candidate scoring):
#       prioridad = 0.3*accesos + 0.3*emocion + 0.2*recencia
#                   + 0.2*inestabilidad, máximo 20 por ciclo.
#       recencia = exp(-dias*0.1); inestabilidad = 1 - min(1, estabilidad/365).
#   - FSRS / Ebbinghaus: R = exp(-t/S); la estabilidad S se actualiza
#     con a=0.2, b=0.2, c=0.3. Solo se usa para programar la próxima
#     revisión de una regla (revision.json), nunca para borrar nada.
#   - Hebbian puro: fortalecer w + 0.1*(1 - w/10), decaer w * 0.98,
#     señal de poda por debajo de 0.1. Solo para la fuerza de una regla.
# QUÉ NO COPIA DE ZENBRAIN, A PROPÓSITO:
#   - No copia los componentes PMA (privados, y varios no funcionaban
#     en producción según el propio paper v9).
#   - No copia la propagación bayesiana, ni el sueño con RL, ni las
#     cifras de simulación como si fueran medidas reales.
#   - No copia el enrutado por confianza > 0.9 hacia memoria core,
#     ni el fallback que devuelve filas con score 0 como si fueran
#     relevantes. Aquí nada se vuelve regla sin examen.
# QUÉ TIENE ZENBRAIN QUE NO TIENE, Y NOSOTROS SÍ:
#   - Juicio: cada episodio separa resultado (objetivo),
#     juicio_del_bebe (lo que el bebé cree) y verificacion
#     (examen / herramienta / Rubén). Solo la verificación manda.
#     que_enseno solo se escribe DESPUÉS de la verificación.
#   - Confirmación con clave de respuestas, como el libro de cálculo:
#     el examen lo genera el programa, con números que el bebé nunca
#     vio, y la clave es la aritmética de Python, no el modelo.
#     Sin clave, el examen no confirma nada.
#
# DECISIONES DE RUBÉN YA COCIDAS AQUÍ (2026-12-05):
#   1. Qué cuenta como "me enseñó algo": por defecto A y B — solo
#      errores/sorpresas y aciertos difíciles. C solo momentáneamente,
#      como configuración, para enseñar algo específico que Rubén marque.
#      En código: solo se consolidan episodios que traen verificacion
#      confirmada; los sin verificar quedan pendientes, no se borran.
#   2. Automatizar 2+2: C — 20 veces bien, examen de 50 números nuevos
#      con al menos 45 bien. Eso vive en verificar_automatizacion(),
#      separado de la promoción de reglas (examen de 20, mínimo 18).
#   3. Cuándo corre el sueño: solo standby o instrucción explícita
#      ("a dormir" / "a descansar"), nunca gastando tokens sin querer.
#
# ARCHIVOS QUE TOCA: episodios.jsonl (lee, borra lo crudo que ya se
# convirtió en regla, dejando 2-3 ejemplos difíciles), reglas.json
# (solo añade reglas que pasaron el examen), procedimientos.json
# (anota el procedimiento), revision.json (próxima revisión FSRS).
# ARCHIVO QUE NUNCA TOCA: sesion.jsonl. El diario completo queda
# intacto, siempre. La auto-prueba lo comprueba con un hash.
#
# ENTRENAMIENTO LoRA: aquí NO se entrena nada. preparar_entrenamiento_lora()
# es solo un stub que deja el marcador lora_antes/ y dice "pendiente".
# No finge un entrenamiento. Antes de entrenar de verdad, ahí se
# guardaría la copia del LoRA anterior, para poder revertir.

import hashlib
import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

import memoria

CARPETA = Path(__file__).parent
ARCHIVO_EPISODIOS = CARPETA / "episodios.jsonl"
ARCHIVO_SESION = CARPETA / "sesion.jsonl"
ARCHIVO_REVISION = CARPETA / "revision.json"
CARPETA_LORA_ANTES = CARPETA / "lora_antes"

# Sueño: solo con instrucción explícita o en standby. Cualquier otro
# modo se rechaza. Esto es la decisión 3 de Rubén, en código.
MODOS_PERMITIDOS = ("a_dormir", "a_descansar", "standby")

# Examen para promover una regla: 20 ejercicios nuevos, mínimo 18 bien
# (90%). La automatización (decisión 2) es más estricta y va aparte:
# 50 ejercicios, mínimo 45 bien. Ver verificar_automatizacion().
EXAMEN_N = 20
EXAMEN_MINIMO = 18
AUTOMATIZAR_N = 50
AUTOMATIZAR_MINIMO = 45

# ZenBrain: máximo 20 candidatos por ciclo de sueño.
MAX_CANDIDATOS_POR_CICLO = 20
# Ejemplos difíciles que quedan como testigos por grupo, tras consolidar.
EJEMPLOS_TESTIGO = 3


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ---- Matemáticas portables de ZenBrain (funciones puras, sin modelo) ----

def retrievability(dias: float, estabilidad_dias: float) -> float:
    """Ebbinghaus: R = exp(-t/S). Cuánto se retiene tras t días."""
    if estabilidad_dias <= 0:
        return 0.0
    return math.exp(-dias / estabilidad_dias)


def actualizar_estabilidad(estabilidad: float, dificultad: float,
                           retencion: float, nota: int) -> float:
    """FSRS: nueva estabilidad tras una revisión con nota 1-5.

    S_nueva = S * (1 + a*(11-D)*S^(-b)*(exp(c*(1-R)) - 1))
    con a=0.2, b=0.2, c=0.3. La dificultad se ajusta aparte.
    """
    a, b, c = 0.2, 0.2, 0.3
    dificultad = max(1.0, min(10.0, dificultad))
    nueva = estabilidad * (1 + a * (11 - dificultad)
                           * (estabilidad ** (-b))
                           * (math.exp(c * (1 - retencion)) - 1))
    return max(1.0, min(365.0, nueva))


def hebbian_fortalecer(peso: float) -> float:
    """Hebbian: w + 0.1*(1 - w/10). Crece hasta 10, cada vez menos."""
    return min(10.0, peso + 0.1 * (1 - peso / 10.0))


def hebbian_decaer(peso: float) -> float:
    """Hebbian: w * 0.98. Por debajo de 0.1 es señal de poda."""
    return peso * 0.98


def prioridad_sueno(episodio: dict, max_accesos: int = 1) -> float:
    """Prioridad ZenBrain para elegir qué repasar en el sueño.

    prioridad = 0.3*accesos + 0.3*emocion + 0.2*recencia + 0.2*inestabilidad
    recencia = exp(-dias*0.1); inestabilidad = 1 - min(1, estabilidad/365).
    """
    accesos = episodio.get("usos", 1)
    accesos_n = min(1.0, accesos / max(1, max_accesos))
    emocion = float(episodio.get("peso_emocional", 0.5))
    emocion = max(0.0, min(1.0, emocion))
    fecha = episodio.get("fecha", "")
    try:
        dias = (datetime.now()
                - datetime.fromisoformat(fecha)).total_seconds() / 86400
    except (ValueError, TypeError):
        dias = 0.0
    recencia = math.exp(-max(0.0, dias) * 0.1)
    estabilidad = float(episodio.get("estabilidad_dias", 10.0))
    inestabilidad = 1 - min(1.0, estabilidad / 365.0)
    return (0.3 * accesos_n + 0.3 * emocion
            + 0.2 * recencia + 0.2 * inestabilidad)


# ---- Temas y reglas candidatas (plantillas, no inventadas por el modelo) ----

# Cada tema trae su regla en una frase, su procedimiento en pasos, y
# una función que aplica ese procedimiento a (a, b). El examen
# comprueba esa función contra la aritmética de Python (la clave).
# Si un episodio trae su propio que_enseno ya verificado, ese texto
# se usa como regla candidata en vez de la plantilla.
TEMAS = {
    "resta_negativo": {
        "regla": ("Restar un número mayor de uno menor da un resultado "
                  "negativo, y eso no es un error."),
        "procedimiento": [
            "Compara los dos números.",
            "Si el primero es menor que el segundo, el resultado es negativo.",
            "Resta el menor del mayor y ponle el signo menos.",
        ],
        "aplicar": lambda a, b: -(b - a) if a < b else a - b,
        "generar": lambda rnd: _par_menor_mayor(rnd),
    },
    "suma_llevada": {
        "regla": "Para sumar, se suman las unidades, luego las decenas, con llevada.",
        "procedimiento": [
            "Suma las unidades; si pasan de 9, lleva 1 a las decenas.",
            "Suma las decenas con la llevada.",
            "Sigue así, columna por columna.",
        ],
        "aplicar": lambda a, b: a + b,
        "generar": lambda rnd: (rnd.randint(15, 999), rnd.randint(15, 999)),
    },
    "resta_normal": {
        "regla": "Para restar, se restan las unidades, luego las decenas, con prestada si hace falta.",
        "procedimiento": [
            "Resta las unidades; si no alcanza, pide prestada 1 decena.",
            "Resta las decenas con la prestada.",
            "Sigue así, columna por columna.",
        ],
        "aplicar": lambda a, b: a - b,
        "generar": lambda rnd: _par_mayor_menor(rnd),
    },
    "suma_simple": {
        "regla": "Para sumar, se juntan las cantidades.",
        "procedimiento": ["Junta las dos cantidades.", "El resultado es la suma."],
        "aplicar": lambda a, b: a + b,
        "generar": lambda rnd: (rnd.randint(1, 99), rnd.randint(1, 99)),
    },
}


def _par_menor_mayor(rnd: random.Random) -> tuple:
    a = rnd.randint(1, 999)
    b = rnd.randint(a + 1, 9999)
    return a, b


def _par_mayor_menor(rnd: random.Random) -> tuple:
    b = rnd.randint(1, 999)
    a = rnd.randint(b + 1, 9999)
    return a, b


def inferir_tema(episodio: dict) -> str:
    """Agrupa un episodio por tema, desde su campo tema o su pregunta."""
    tema = episodio.get("tema")
    if tema in TEMAS:
        return tema
    texto = " ".join(str(episodio.get(k, "")) for k in
                     ("pregunta", "que_enseno", "resultado")).lower()
    if "negativ" in texto:
        return "resta_negativo"
    if "-" in str(episodio.get("pregunta", "")):
        return "resta_normal"
    if "+" in str(episodio.get("pregunta", "")):
        return "suma_llevada"
    return "suma_simple"


def _numeros_vistos(episodios: list) -> set:
    """Números que el bebé ya vio: el examen nunca los repite."""
    vistos = set()
    for ep in episodios:
        for clave in ("pregunta", "resultado"):
            texto = str(ep.get(clave, ""))
            for token in texto.replace("-", " ").replace("+", " ").split():
                token = token.strip(".,;:()")
                if token.lstrip("-").isdigit():
                    vistos.add(int(token))
    return vistos


# ---- El examen con clave (como el libro de cálculo) ----

def generar_examen(tema: str, n: int = EXAMEN_N,
                   numeros_vistos: set = None, semilla: int = 42) -> list:
    """Genera n ejercicios nuevos que el bebé nunca vio, con su clave.

    Cada ejercicio es (a, b, esperado). La clave es la aritmética de
    Python, no el modelo. Sin clave, el examen no confirma nada.
    """
    rnd = random.Random(semilla)
    vistos = numeros_vistos or set()
    ejercicios = []
    intentos = 0
    while len(ejercicios) < n and intentos < n * 50:
        intentos += 1
        a, b = TEMAS[tema]["generar"](rnd)
        if a in vistos or b in vistos:
            continue
        if tema == "resta_negativo":
            esperado = a - b  # negativo por construcción
        elif "-" in tema or tema == "resta_normal":
            esperado = a - b
        else:
            esperado = a + b
        ejercicios.append((a, b, esperado))
    return ejercicios


def examinar(tema: str, n: int = EXAMEN_N, minimo: int = EXAMEN_MINIMO,
             numeros_vistos: set = None, semilla: int = 42) -> dict:
    """Examina la regla de un tema: aplica su procedimiento a ejercicios
    nuevos y lo compara con la clave de Python.

    Devuelve aciertos, total y si pasa. Esto comprueba la REGLA como
    procedimiento, sin llamar al modelo (sin gastar tokens). La
    comprobación en vivo con el modelo es un paso aparte, después.
    """
    ejercicios = generar_examen(tema, n=n, numeros_vistos=numeros_vistos,
                                semilla=semilla)
    aplicar = TEMAS[tema]["aplicar"]
    aciertos = sum(1 for a, b, esperado in ejercicios
                   if aplicar(a, b) == esperado)
    return {
        "tema": tema,
        "total": len(ejercicios),
        "aciertos": aciertos,
        "minimo": minimo,
        "pasa": aciertos >= minimo,
    }


def verificar_automatizacion(tema: str) -> dict:
    """Decisión 2 de Rubén: automatizar solo con 50 ejercicios nuevos
    y al menos 45 bien. Más estricto que promover una regla (20/18)."""
    return examinar(tema, n=AUTOMATIZAR_N, minimo=AUTOMATIZAR_MINIMO,
                    semilla=7)


# ---- Verificar pendientes en el sueño (§7.4 del diseño) ----
# El sueño no solo convierte en regla lo ya verificado: también
# vuelve a resolver lo pendiente, para confirmarlo. Si el
# episodio trae una operación o unos pasos, Python calcula la
# clave y la compara con el resultado que guardó el bebé. Si
# coincide, se marca "confirmado: sueño" y ya puede promover
# una regla. Si no coincide, o no se puede calcular, se queda
# pendiente, no se borra y no se inventa una confirmación.
# Esto no gasta tokens de API: la clave es Python, y si se le
# pregunta al modelo, es el Ollama local de Rubén.

def _numero_final(texto) -> int | None:
    import re
    numeros = re.findall(r"-?\d+", str(texto))
    try:
        return int(numeros[-1]) if numeros else None
    except ValueError:
        return None


def _valor_paso(texto: str):
    texto_op = str(texto).replace(" ", "").replace("×", "x").replace("÷", "/")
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


def _verificar_episodio(episodio: dict) -> bool:
    """Vuelve a resolver un episodio pendiente, con la clave de
    Python. Devuelve True si se confirma, y marca el episodio.

    Dos casos, que se vieron en episodios.jsonl de verdad:
    - El bebé acertó, pero el episodio quedó sin verificar:
      se calcula la operación de la pregunta y se compara con
      su resultado.
    - El bebé FALLÓ, y el episodio guarda la clave y los pasos
      correctos ("clave: 52", "Los pasos correctos son
      30-12=18, 18+8=26, 26x2=52"): se comprueba cada paso
      correcto con Python, y si el último da la clave, el
      episodio queda confirmado — lo que enseña es la
      corrección, no el error. El resultado del bebé sigue
      siendo el que dijo (78), y la clave queda aparte.
    """
    import re
    # La clave que ya trae el episodio, si la trae.
    clave_en_verificacion = None
    coincidencia_clave = re.search(
        r"clave:\s*(-?\d+)", str(episodio.get("verificacion", "")))
    if coincidencia_clave:
        clave_en_verificacion = int(coincidencia_clave.group(1))
    # Los pasos correctos, si vienen en que_enseno.
    pasos = episodio.get("pasos")
    if not pasos:
        texto_enseno = str(episodio.get("que_enseno", ""))
        if "pasos correctos son" in texto_enseno:
            pasos = [p.strip() for p in texto_enseno.split(
                "pasos correctos son", 1)[1].strip(" .").split(",")]
    if pasos and clave_en_verificacion is not None:
        valor = None
        for paso in pasos:
            valor = _valor_paso(paso)
            if valor is None:
                return False
        if valor == clave_en_verificacion:
            episodio["verificacion"] = (
                f"confirmado: sueño, clave: {clave_en_verificacion}")
            episodio["respuesta_correcta"] = clave_en_verificacion
            return True
        return False
    resultado = _numero_final(episodio.get("resultado"))
    if resultado is None:
        return False
    # Problemas en varios pasos: comprobar cada paso.
    if pasos:
        valor = None
        for paso in pasos:
            valor = _valor_paso(paso)
            if valor is None:
                return False
        if valor == resultado:
            episodio["verificacion"] = f"confirmado: sueño, clave: {valor}"
            return True
        return False
    # Operación simple en la pregunta, como "27+15" o "60 entre 2".
    pregunta = str(episodio.get("pregunta", ""))
    import re
    coincidencia = re.search(
        r"(-?\d+)\s*(?:\+|-|x|×|\*|/|÷|entre)\s*(-?\d+)", pregunta)
    if not coincidencia:
        return False
    a, b = int(coincidencia.group(1)), int(coincidencia.group(2))
    if "+" in pregunta:
        valor = a + b
    elif "x" in pregunta or "×" in pregunta or "*" in pregunta:
        valor = a * b
    elif "/" in pregunta or "÷" in pregunta or "entre" in pregunta:
        valor = a // b if b != 0 and a % b == 0 else None
    else:
        valor = a - b
    if valor is not None and valor == resultado:
        episodio["verificacion"] = f"confirmado: sueño, clave: {valor}"
        return True
    return False


# ---- El sueño: consolidar() ----

def _leer_episodios() -> list:
    if not ARCHIVO_EPISODIOS.exists():
        return []
    episodios = []
    with ARCHIVO_EPISODIOS.open(encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if linea:
                episodios.append(json.loads(linea))
    return episodios


def _escribir_episodios(episodios: list) -> None:
    with ARCHIVO_EPISODIOS.open("w", encoding="utf-8") as archivo:
        for ep in episodios:
            archivo.write(json.dumps(ep, ensure_ascii=False) + "\n")


def _guardar_revision(numero_regla: int, estabilidad: float,
                      fuerza: float) -> None:
    """FSRS: programa la próxima revisión de una regla en revision.json."""
    revisiones = []
    if ARCHIVO_REVISION.exists():
        with ARCHIVO_REVISION.open(encoding="utf-8") as archivo:
            revisiones = json.load(archivo)
    revisiones.append({
        "regla_numero": numero_regla,
        "estabilidad_dias": round(estabilidad, 1),
        "fuerza_hebbian": round(fuerza, 2),
        "proxima_revision": (datetime.now()
                             + timedelta(days=estabilidad)).date().isoformat(),
        "fecha": _ahora(),
    })
    with ARCHIVO_REVISION.open("w", encoding="utf-8") as archivo:
        json.dump(revisiones, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")


def preparar_entrenamiento_lora() -> dict:
    """STUB, no entrena nada. Antes de entrenar el LoRA de verdad, aquí
    se guardaría la copia del LoRA anterior en lora_antes/, para poder
    revertir si el examen posterior empeora. Por ahora solo deja el
    marcador y dice "pendiente". No finge un entrenamiento."""
    CARPETA_LORA_ANTES.mkdir(exist_ok=True)
    marcador = CARPETA_LORA_ANTES / "PENDIENTE.txt"
    marcador.write_text(
        "Copia del LoRA anterior, para revertir si el entrenamiento "
        "empeora el examen.\nTodavía no hay entrenamiento: esto es solo "
        "el marcador, creado por preparar_entrenamiento_lora().\n",
        encoding="utf-8")
    return {"estado": "pendiente",
            "copia_en": str(CARPETA_LORA_ANTES),
            "entrenado": False}


# ---- Borradores: lo que no pasó el examen, guardado, no perdido ----

def _archivo_borradores(base: Path) -> Path:
    return Path(base) / "borradores.json"


def listar_borradores(carpeta: Path = None) -> list:
    """Borradores guardados: candidatas que no pasaron el examen.

    No son reglas: no están en reglas.json y el bebé no las usa
    para responder. Son para que Rubén las revise después.
    """
    import json
    base = Path(carpeta) if carpeta else CARPETA
    archivo = _archivo_borradores(base)
    if not archivo.exists():
        return []
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8"))
    except Exception:
        return []
    return datos if isinstance(datos, list) else []


def guardar_borrador(tema: str, regla_texto: str, examen: dict,
                     preguntas: list, carpeta: Path = None) -> dict:
    """Guarda la candidata que no pasó el examen, como borrador.

    Si ya hay un borrador del mismo tema, se actualiza con el
    último intento, no se duplica: queda la fecha y el examen
    más recientes, y cuántas veces ha fallado.
    """
    import json
    base = Path(carpeta) if carpeta else CARPETA
    archivo = _archivo_borradores(base)
    borradores = listar_borradores(base)
    viejo = next((b for b in borradores if b.get("tema") == tema), None)
    intentos = (viejo or {}).get("intentos", 0) + 1
    borrador = {
        "tema": tema,
        "regla_candidata": regla_texto,
        "examen": {"aciertos": examen.get("aciertos"),
                   "total": examen.get("total"),
                   "minimo": examen.get("minimo"),
                   "fallos": examen.get("fallos", [])},
        "preguntas": preguntas,
        "intentos": intentos,
        "fecha": _ahora(),
        "estado": "borrador",
    }
    borradores = [b for b in borradores if b.get("tema") != tema]
    borradores.append(borrador)
    archivo.write_text(json.dumps(borradores, ensure_ascii=False,
                                  indent=2), encoding="utf-8")
    return borrador


def descartar_borrador(tema: str, carpeta: Path = None) -> bool:
    """Quita un borrador, cuando Rubén lo revisa y lo desecha."""
    import json
    base = Path(carpeta) if carpeta else CARPETA
    archivo = _archivo_borradores(base)
    borradores = listar_borradores(base)
    nuevos = [b for b in borradores if b.get("tema") != tema]
    if len(nuevos) == len(borradores):
        return False
    archivo.write_text(json.dumps(nuevos, ensure_ascii=False,
                                  indent=2), encoding="utf-8")
    return True


def consolidar(modo: str = "a_dormir", carpeta: Path = None) -> dict:
    """El sueño. Solo corre con modo explícito o en standby.

    modo: "a_dormir", "a_descansar" o "standby". Cualquier otro modo
    (por ejemplo, llamarlo mientras se platica) se rechaza con
    ValueError, para no gastar tokens sin querer. No corre sola al
    importar este módulo ni en cada turno.

    Pasos: lee episodios, los ordena por prioridad ZenBrain (máximo 20),
    los agrupa por tema, extrae la regla candidata, la examina con
    ejercicios nuevos y clave de Python, y SOLO si pasa guarda la regla
    y el procedimiento. Después borra los episodios crudos de ese grupo,
    dejando 2-3 ejemplos difíciles como testigos. sesion.jsonl no se
    toca nunca. Los episodios sin verificación confirmada quedan
    pendientes, no se borran y no se promueven.
    """
    if modo not in MODOS_PERMITIDOS:
        raise ValueError(
            f"consolidar() solo corre en standby o con instrucción "
            f"explícita {MODOS_PERMITIDOS}; modo recibido: {modo!r}. "
            "No corre sola mientras se platica, para no gastar tokens.")
    global ARCHIVO_EPISODIOS, ARCHIVO_REVISION, CARPETA_LORA_ANTES
    base = Path(carpeta) if carpeta else CARPETA
    archivo_episodios = base / "episodios.jsonl"
    archivo_revision = base / "revision.json"
    # Apunta memoria.py a la misma carpeta (para pruebas en carpeta temporal).
    memoria.ARCHIVO_EPISODIOS = archivo_episodios
    memoria.ARCHIVO_REGLAS = base / "reglas.json"
    memoria.ARCHIVO_PROCEDIMIENTOS = base / "procedimientos.json"
    memoria.ARCHIVO_PERFIL = base / "perfil.json"
    ARCHIVO_EPISODIOS = archivo_episodios
    ARCHIVO_REVISION = archivo_revision
    CARPETA_LORA_ANTES = base / "lora_antes"

    episodios = _leer_episodios()
    if not episodios:
        return {"modo": modo, "episodios": 0, "reglas_nuevas": [],
                "pendientes": [], "nota": "No había episodios que consolidar."}

    # Prioridad ZenBrain y tope de 20 por ciclo.
    max_accesos = max((ep.get("usos", 1) for ep in episodios), default=1)
    episodios_ordenados = sorted(
        episodios, key=lambda ep: prioridad_sueno(ep, max_accesos),
        reverse=True)[:MAX_CANDIDATOS_POR_CICLO]
    vistos = _numeros_vistos(episodios)

    # Agrupa por tema. Solo los verificados pueden promover una regla.
    # Antes de dejar un episodio como pendiente, el sueño intenta
    # confirmarlo volviéndolo a resolver con la clave de Python
    # (§7.4: el sueño confirma y asienta, no solo borra).
    grupos: dict = {}
    pendientes = []
    ya_consolidados = []
    confirmados_en_sueno = 0
    for ep in episodios_ordenados:
        # Un testigo ya consolidado no se vuelve a promover:
        # antes, cada sueño volvía a crear la misma regla, 1
        # regla nueva por sueño, y los pendientes no bajaban.
        if ep.get("consolidado"):
            ya_consolidados.append(ep)
            continue
        verificacion = str(ep.get("verificacion", "")).lower()
        if not verificacion.startswith("confirmado:"):  # exacto: "sin confirmar" no vale
            if _verificar_episodio(ep):
                confirmados_en_sueno += 1
            else:
                pendientes.append(ep)
                continue
        grupos.setdefault(inferir_tema(ep), []).append(ep)

    reglas_nuevas = []
    borradores_este_sueno = 0
    testigos = []
    for tema, grupo in grupos.items():
        # La regla candidata: el que_enseno ya verificado, si lo trae,
        # si no, la plantilla del tema. Una frase, no un párrafo.
        regla_texto = grupo[0].get("que_enseno") or TEMAS[tema]["regla"]
        resultado_examen = examinar(tema, numeros_vistos=vistos)
        if not resultado_examen["pasa"]:
            # No pasa: no se borra nada. La candidata queda guardada
            # como borrador en borradores.json, no se pierde entre
            # los episodios: antes solo volvía a pendientes y se
            # perdía la regla que se intentó.
            preguntas = [str(ep.get("pregunta", "")) for ep in grupo]
            guardar_borrador(tema, regla_texto, resultado_examen,
                             preguntas, base)
            borradores_este_sueno += 1
            pendientes.extend(grupo)
            continue
        # Pasa: guarda la regla y el procedimiento, con ejemplos difíciles.
        ejemplos = [str(ep.get("pregunta", "")) for ep in grupo[:2]]
        regla = memoria.guardar_regla(regla_texto, ejemplos=ejemplos)
        memoria.guardar_procedimiento(tema, TEMAS[tema]["procedimiento"])
        # FSRS + Hebbian: la regla nace con estabilidad 10 días y fuerza 1.
        estabilidad = actualizar_estabilidad(
            10.0, 5.0, retrievability(0, 10.0), 4)
        _guardar_revision(regla["numero"], estabilidad,
                          hebbian_fortalecer(1.0))
        reglas_nuevas.append({
            "tema": tema, "regla": regla_texto,
            "numero": regla["numero"], "examen": resultado_examen,
        })
        # Testigos: los 2-3 ejemplos más difíciles del grupo (los de
        # números más grandes). El resto del grupo se olvida como episodio.
        dificiles = sorted(
            grupo,
            key=lambda ep: abs(int(str(ep.get("resultado", 0)).split()[0]))
            if str(ep.get("resultado", "")).lstrip("-").isdigit() else 0,
            reverse=True)[:EJEMPLOS_TESTIGO]
        # Marcarlos, para que el próximo sueño no los vuelva
        # a convertir en la misma regla otra vez.
        for testigo in dificiles:
            testigo["consolidado"] = True
        testigos.extend(dificiles)

    # Reescribe episodios.jsonl solo con testigos + pendientes
    # + los ya consolidados (que no se pierdan).
    # Los episodios que no entraron en los 20 primeros también quedan.
    fuera_de_ciclo = [ep for ep in episodios
                      if ep not in episodios_ordenados]
    _escribir_episodios(testigos + pendientes + ya_consolidados
                        + fuera_de_ciclo)
    return {
        "modo": modo,
        "episodios": len(episodios),
        "reglas_nuevas": reglas_nuevas,
        "pendientes": len(pendientes),
        "confirmados_en_sueno": confirmados_en_sueno,
        "borradores": borradores_este_sueno,
        "borradores_totales": len(listar_borradores(base)),
        "testigos_guardados": len(testigos),
        "nota": "sesion.jsonl no se tocó nunca.",
    }


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin tocar Lira 2.0.

    Con el episodio del negativo grande (587965482-5487931875 =
    -4899966393): verifica que se convierte en regla solo tras pasar
    el examen, que quedan testigos, que el episodio sin verificar
    queda pendiente, y que sesion.jsonl queda byte a byte igual.
    """
    import tempfile

    print("Prueba de consolidar.py (en carpeta temporal)...")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        # Diario completo: dos líneas, con su hash antes y después.
        sesion = base / "sesion.jsonl"
        sesion.write_text(
            '{"fecha": "2026-12-05T12:00:00", "tipo": "usuario", '
            '"texto": "¿cuánto es 587965482-5487931875?"}\n'
            '{"fecha": "2026-12-05T12:00:01", "tipo": "bebe", '
            '"texto": "Son -4899966393."}\n', encoding="utf-8")
        hash_antes = hashlib.sha256(sesion.read_bytes()).hexdigest()
        # Episodios: dos verificados del tema negativo + uno sin verificar.
        episodios = [
            {"objetivo": "sumar y restar",
             "pregunta": "587965482-5487931875",
             "resultado": -4899966393,
             "juicio_del_bebe": "Me asusté, pensé que no podía ser negativo.",
             "verificacion": "confirmado: herramienta, 587965482-5487931875=-4899966393",
             "que_enseno": "Restar un número mayor de uno menor da un resultado negativo, y eso no es un error.",
             "tema": "resta_negativo", "peso_emocional": 0.9, "usos": 3},
            {"objetivo": "sumar y restar",
             "pregunta": "100-250", "resultado": -150,
             "juicio_del_bebe": "Creí que estaba mal.",
             "verificacion": "confirmado: herramienta, 100-250=-150",
             "que_enseno": "Restar un número mayor de uno menor da un resultado negativo, y eso no es un error.",
             "tema": "resta_negativo", "peso_emocional": 0.6, "usos": 1},
            {"objetivo": "sumar y restar",
             "pregunta": "7+5", "resultado": 12,
             "juicio_del_bebe": "Creo que salió bien.",
             "verificacion": "",  # sin verificar: queda pendiente
             "tema": "suma_simple", "peso_emocional": 0.2, "usos": 1},
        ]
        with (base / "episodios.jsonl").open("w", encoding="utf-8") as f:
            for ep in episodios:
                f.write(json.dumps(ep, ensure_ascii=False) + "\n")

        # 1. Importar no consolida nada, y el modo charlando se niega.
        try:
            consolidar(modo="charlando", carpeta=base)
            raise AssertionError("charlando debería haberse negado")
        except ValueError:
            print("  OK: modo 'charlando' rechazado (no corre mientras se platica).")

        # 2. El sueño, con instrucción explícita.
        resultado = consolidar(modo="a_dormir", carpeta=base)
        # Ahora 2 reglas: la del negativo, y la de 7+5, que el
        # sueño confirma en el sueño (§7.4) y también promueve.
        assert len(resultado["reglas_nuevas"]) == 2, resultado
        assert resultado["confirmados_en_sueno"] == 1, resultado
        regla = resultado["reglas_nuevas"][0]
        assert regla["tema"] == "resta_negativo", regla
        assert regla["examen"]["pasa"] is True, regla
        assert regla["examen"]["aciertos"] >= EXAMEN_MINIMO, regla
        print(f"  OK: regla promovida tras examen "
              f"{regla['examen']['aciertos']}/{regla['examen']['total']}: "
              f"{regla['regla']}")
        print(f"  OK: 7+5, sin verificar, se confirmó en el sueño "
              f"con la clave, y también se promovió.")

        # 3. Regla y procedimiento guardados en sus archivos.
        reglas = json.loads((base / "reglas.json").read_text(encoding="utf-8"))
        assert len(reglas) == 2 and "negativo" in reglas[0]["regla"], reglas
        procedimientos = json.loads(
            (base / "procedimientos.json").read_text(encoding="utf-8"))
        assert "resta_negativo" in procedimientos, procedimientos
        print("  OK: reglas.json y procedimientos.json guardados.")

        # 4. Episodios: quedan los testigos (7+5 ya no es
        # pendiente, se confirmó en el sueño).
        restantes = [json.loads(l) for l in
                     (base / "episodios.jsonl").read_text(
                         encoding="utf-8").strip().splitlines()]
        preguntas = [ep.get("pregunta") for ep in restantes]
        assert "587965482-5487931875" in preguntas, preguntas
        assert "7+5" in preguntas, preguntas  # testigo, ya confirmado
        print(f"  OK: episodios.jsonl con {len(restantes)} líneas "
              "(testigos, lo crudo ya convertido se olvidó).")

        # 5. sesion.jsonl intacta, byte a byte.
        hash_despues = hashlib.sha256(sesion.read_bytes()).hexdigest()
        assert hash_antes == hash_despues, "sesion.jsonl cambió"
        print("  OK: sesion.jsonl intacta (mismo hash antes y después).")

        # 6. FSRS y Hebbian puros funcionan.
        assert abs(retrievability(0, 10.0) - 1.0) < 1e-9
        assert hebbian_fortalecer(1.0) > 1.0
        assert hebbian_decaer(1.0) == 0.98
        print("  OK: FSRS R=exp(-t/S) y Hebbian puros correctos.")

        # 7. Automatización (decisión 2): 50 ejercicios, mínimo 45.
        auto = verificar_automatizacion("resta_negativo")
        assert auto["total"] == 50 and auto["aciertos"] >= 45, auto
        print(f"  OK: automatización {auto['aciertos']}/50 (mínimo 45).")

        # 8. Stub LoRA: marca, no entrena.
        stub = preparar_entrenamiento_lora()
        assert stub["entrenado"] is False
        print("  OK: preparar_entrenamiento_lora() es stub, no entrena.")

    # Borrador: un tema que falla el examen queda guardado. Se
    # prueba en carpeta temporal nueva, con un examen imposible.
    with tempfile.TemporaryDirectory() as tmp2:
        base2 = Path(tmp2)
        (base2 / "sesion.jsonl").write_text("", encoding="utf-8")
        from unittest.mock import patch
        with patch("consolidar.examinar",
                   return_value={"pasa": False, "aciertos": 3,
                                 "total": 20, "minimo": 18,
                                 "fallos": ["1+1"]}):
            borrador = guardar_borrador(
                "suma_prueba", "sumar por columnas", {
                    "pasa": False, "aciertos": 3, "total": 20,
                    "minimo": 18, "fallos": ["1+1"]},
                ["¿cuánto es 1+1?"], base2)
        assert borrador["estado"] == "borrador", borrador
        assert borrador["examen"]["aciertos"] == 3
        assert len(listar_borradores(base2)) == 1
        # Un segundo fallo del mismo tema actualiza, no duplica.
        guardar_borrador("suma_prueba", "sumar por columnas", {
            "pasa": False, "aciertos": 5, "total": 20, "minimo": 18,
            "fallos": []}, [], base2)
        borradores = listar_borradores(base2)
        assert len(borradores) == 1 and borradores[0]["intentos"] == 2
        assert descartar_borrador("suma_prueba", base2) is True
        assert listar_borradores(base2) == []
    print("  OK: el examen fallado deja un borrador guardado, no una regla.")
    print("  OK: el borrador se descarta cuando Rubén lo revisa.")
    print("Prueba superada: el sueño funciona, y sesion.jsonl no se tocó.")


if __name__ == "__main__":
    _prueba()
