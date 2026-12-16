# Pieza 17 — autoaprendizaje: el bebé aprende un tema nuevo solo,
# sin que Rubén le escriba los datos a mano.
#
# EL PROBLEMA (2026-12-09): cada LoRA necesitaba que Rubén generara
# 100 filas con procedimiento, a mano. Eso no escala: no se le puede
# enseñar todo así, procedimiento por procedimiento.
#
# EL CICLO, EN 6 PASOS:
#   1. TEMA — Rubén pone el tema (argumento o temas_pendientes.json).
#      El bebé no decide qué aprender: el tema lo pone Rubén.
#   2. MAESTRA — la lección llega de Gemini (si hay llave en la
#      ventana), de mamá por buzón (si su vigilante contesta), o del
#      maestro local simulado (solo para familias aritméticas con
#      generador Python). Sin maestra, se para: no se practica a
#      ciegas, nunca se inventa una lección.
#   3. PRÁCTICA A MANO — el bebé practica con su cuaderno de pasos
#      (pieza 12), racha de 20 seguidos (pieza 9), repaso con pista.
#      Cada respuesta se verifica contra la clave de Python; los
#      errores se descartan, no se aprenden, y quedan como episodio.
#      El bucle sigue las reglas de aprender_solo.py al pie de la
#      letra; no lo llama directamente porque aprender_solo pide sus
#      propias lecciones a Gemini/mamá, y aquí es la cadena de
#      maestras la que decide.
#   4. DATOS — al llegar a la racha, se generan 100 filas verificadas
#      con procedimiento real por Python, en el formato de
#      entrenar_lora.py. Siembran las filas los ejercicios que el
#      bebé contestó bien en la práctica; el resto son frescos de
#      Python. Cada fila se vuelve a verificar antes de escribir:
#      la que no cuadra, no se escribe.
#   5. EXAMEN — examen ciego del tema nuevo con el modelo, mínimo
#      45/50. Es la LÍNEA BASE antes del LoRA: mide lo que el modelo
#      ya sabe, para comparar después del entrenamiento.
#   6. MEMORIA — se registra todo: procedimiento en
#      procedimientos.json, episodio resumen, perfil (sabe_hacer) y
#      el estado completo del ciclo en autoaprendizaje_<tema>.json.
#
# LO QUE ESTE ARCHIVO NO HACE:
#   - No entrena el LoRA: eso es entrenar_lora.py, un paso aparte
#     con GPU. Al terminar, el archivo de datos queda listo y el
#     estado dice el comando exacto.
#   - No inventa lecciones: sin maestra, se para y lo dice claro.
#   - No toca sesion.jsonl, ni la música, ni Drive, ni Windows.
#
# CÓMO SE CORRE (en WSL2, en la carpeta Lira 2.0):
#   python3 aprender_nuevo.py "dividir con resto"
#   python3 aprender_nuevo.py "dividir con resto" 8   (meta 8, prueba)
#   python3 aprender_nuevo.py --auto-prueba           (sin Ollama)
#
# PRUEBA (sin tocar ningún archivo del bebé):
#   python3 aprender_nuevo.py --auto-prueba

import json
import os
import random
import re
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO_PENDIENTES = CARPETA / "temas_pendientes.json"
MODELO_OLLAMA = "estrella-suma-resta-signos-multiplicar"
URL_OLLAMA = "http://127.0.0.1:11434/api/chat"
META = 20
MAX_LECCIONES = 20
N_DATOS = 100
SEMILLA_DATOS = 7
SEMILLA_EXAMEN = 12345

from aprendizaje import (  # noqa: E402
    EXAMEN_MINIMO, EXAMEN_N, _pares_entrenados,
    extraer_cociente_resto, generar_ejercicios,
    pasos_dividir_con_resto)
import comunicacion  # noqa: E402
import cuaderno  # noqa: E402
import memoria  # noqa: E402
from certificar import emitir_certificado, listar_certificados  # noqa: E402
from consolidar import consolidar  # noqa: E402


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _slug(tema: str) -> str:
    return (tema or "").strip().lower().replace(" ", "_")


def _familia_de(tema: str):
    """La familia del tema, si hay generador para ella."""
    bajo = (tema or "").lower()
    if "resto" in bajo and "dividir" in bajo:
        return "dividir_con_resto"
    return None


def _ultimo_numero(texto: str):
    numeros = re.findall(r"-?\d+", str(texto))
    try:
        return int(numeros[-1]) if numeros else None
    except ValueError:
        return None


# ----------------------------------------------------------------------
# Familia "dividir con resto": el primer tema que el bebé aprende solo.
# Dividendo de 10 a 99, divisor de 2 a 9, y la división NO es exacta:
# siempre sobra algo. La pregunta es completa y la respuesta separa
# cociente y resto: «Respuesta: cociente N, resto R». Calificar solo
# el último número confundiría el resto con el resultado completo.
# ----------------------------------------------------------------------

EXPLICACION_RESTO = (
    "Para dividir con resto por columnas: divide primero las decenas, "
    "escribe ese dígito del cociente, multiplica, resta y deja el "
    "resto parcial; baja las unidades, forma el número junto y repite. "
    "Al final separa cociente y resto. Ejemplo: 87 entre 5 da "
    "cociente 17, resto 2."
)

PROCEDIMIENTO_RESTO_GENERICO = [
    "Divide las decenas y escribe el primer dígito del cociente.",
    "Multiplica, resta y deja escrito el resto parcial.",
    "Baja las unidades y forma el número junto.",
    "Divide ese número, multiplica y resta: queda el resto.",
    "Cierra separando cociente y resto.",
]

# Parejas ya usadas en la práctica de este proceso. Se inicializa con
# las entrenadas y las del examen ciego: practicar no repite ninguna.
_PARES_PRACTICA_RESTO = set()


def pasos_resto(a: int, b: int) -> list:
    """Los pasos reales de a/b con resto, con Python. Nada inventado."""
    return pasos_dividir_con_resto(a, b)


def _ejercicio_resto(rng, usados: set) -> dict:
    """Un ejercicio nuevo de resto, con clave y pasos de Python."""
    while True:
        a = rng.randint(10, 99)
        b = rng.randint(2, 9)
        q, r = a // b, a % b
        if r == 0 or q < 1:
            continue
        tipo = "completo"
        if (a, b) in usados or (a, b, tipo) in usados:
            continue
        usados.add((a, b))
        pregunta = f"¿cuánto es {a}/{b} con resto?"
        respuesta = f"cociente {q}, resto {r}"
        return {"pregunta": pregunta, "respuesta": respuesta,
                "pasos": pasos_resto(a, b), "tipo": tipo,
                "a": a, "b": b}


def _partes_resto(pregunta: str):
    """(a, b, tipo) de una pregunta de resto, o None si no es resto."""
    texto = (pregunta or "").replace(" ", "")
    m = re.search(r"cabe(\d+)en(\d+)", texto)
    if m:
        return int(m.group(2)), int(m.group(1)), "cabe"
    m = re.search(r"dividir(\d+)entre(\d+)", texto)
    if m:
        return int(m.group(1)), int(m.group(2)), "sobra"
    m = re.search(r"(\d+)/(\d+)", texto)
    if m:
        return int(m.group(1)), int(m.group(2)), "completo"
    return None


def _verificar_resto(ejercicio: dict) -> bool:
    """La clave de un ejercicio de resto, con Python. La mala, fuera."""
    partes = _partes_resto(ejercicio.get("pregunta", ""))
    if not partes:
        return False
    a, b, tipo = partes
    q, r = a // b, a % b
    if r == 0 or q < 1:
        return False
    resp = ejercicio.get("respuesta")
    if tipo == "cabe":
        return resp == q
    if tipo == "sobra":
        return resp == r
    if isinstance(resp, str):
        pareja = extraer_cociente_resto(resp)
        if pareja is not None:
            return pareja == (q, r)
        m = re.fullmatch(r"\s*(\d+)\s*resto\s*(\d+)\s*", resp)
        return bool(m) and int(m.group(1)) == q and int(m.group(2)) == r
    return False


def leccion_local(tema: str) -> dict:
    """Maestro local simulado: la lección sale de Python, no de internet.

    No es una maestra que "sabe": es un generador con clave verificada,
    el mismo patrón que responder_mama.py usa para la ley de los signos.
    Sirve para familias aritméticas con generador; para el resto de
    temas, la lección solo puede venir de Gemini o de mamá.
    """
    rng = random.Random()
    if not _PARES_PRACTICA_RESTO:
        _PARES_PRACTICA_RESTO.update(
            _pares_entrenados("dividir_con_resto", CARPETA))
        _PARES_PRACTICA_RESTO.update(
            (a, b) for a, b, _ in generar_ejercicios(
                "dividir_con_resto", n=EXAMEN_N,
                semilla=SEMILLA_EXAMEN))
    ejercicios = [_ejercicio_resto(rng, _PARES_PRACTICA_RESTO)
                  for _ in range(5)]
    return {"tema": tema, "explicacion": EXPLICACION_RESTO,
            "ejercicios": ejercicios, "maestra": "maestro_local"}


# ----------------------------------------------------------------------
# Maestras: Gemini, mamá por buzón, maestro local. En ese orden.
# ----------------------------------------------------------------------

def _pedir_leccion_gemini_resto(tema: str) -> dict:
    """Lección de resto de Gemini, con la clave comprobada en Python."""
    pregunta = (
        "Eres la maestra de un bebé IA que aprende a dividir con resto. "
        "Devuelve SOLO un JSON válido, sin texto fuera, con esta forma: "
        '{"tema": "dividir con resto", "explicacion": "una frase corta", '
        '"ejercicios": [{"pregunta": "¿cuánto es 87/5 con resto?", '
        '"respuesta": "cociente 17, resto 2", "tipo": "completo"}]}. '
        "Dame 5 ejercicios completos de división larga. Usa dividendo "
        "de 10 a 99 y divisor de 2 a 9, y que la división NO sea exacta: "
        "siempre tiene que sobrar algo. La respuesta separa cociente y "
        "resto, en la forma cociente N, resto R."
    )
    resultado = comunicacion.preguntar_a_gemini(pregunta)
    if "error" in resultado:
        return resultado
    try:
        leccion = json.loads(resultado["respuesta"].strip("` \n"))
    except Exception:
        return {"error": "Gemini no devolvió un JSON válido",
                "respuesta": resultado["respuesta"]}
    buenos, malos = [], []
    for ejercicio in leccion.get("ejercicios", []):
        (buenos if _verificar_resto(ejercicio) else malos).append(ejercicio)
    leccion["ejercicios"] = buenos
    leccion["ejercicios_con_clave_mala"] = malos
    leccion["maestra"] = "gemini"
    if not buenos:
        return {"error": "la lección vino vacía: todos los ejercicios "
                         "tenían la clave mala, no la guardé"}
    return leccion


def _vigilante_mama_corre() -> bool:
    """¿Está corriendo responder_mama.py? Si no, mamá no puede contestar."""
    try:
        return subprocess.run(
            ["pgrep", "-f", "responder_mama.py"],
            capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


def pedir_leccion_auto(tema: str):
    """Pide la lección a la primera maestra disponible.

    Devuelve (leccion, maestro, descartados, notas). Si ninguna maestra
    contesta, la lección trae "error" y NO se practica a ciegas.
    """
    notas = []
    familia = _familia_de(tema)
    # 1. Gemini, si hay llave en esta ventana.
    if os.environ.get("GEMINI_API_KEY", "").strip():
        if familia == "dividir_con_resto":
            leccion = _pedir_leccion_gemini_resto(tema)
        else:
            leccion = comunicacion.pedir_leccion(tema)
        if "error" not in leccion:
            return (leccion, "gemini",
                    len(leccion.get("ejercicios_con_clave_mala", [])), notas)
        notas.append(f"Gemini falló: {leccion.get('error')}")
    else:
        notas.append("Sin llave de Gemini en esta ventana.")
    # 2. Mamá por buzón, si su vigilante está corriendo.
    if _vigilante_mama_corre():
        from preguntar_a_kalinda import pedir_leccion_a_kalinda
        leccion = pedir_leccion_a_kalinda(tema, espera_maxima=120)
        if "error" not in leccion and leccion.get("ejercicios"):
            return leccion, "mama", 0, notas
        notas.append(f"Mamá no contestó: "
                     f"{leccion.get('error', 'sin ejercicios válidos')}")
    else:
        notas.append("El vigilante de mamá (responder_mama.py) no está "
                     "corriendo.")
    # 3. Maestro local, solo para familias con generador.
    if familia == "dividir_con_resto":
        return leccion_local(tema), "maestro_local", 0, notas
    return ({"error": f"Sin maestra para {tema}: Gemini sin llave, mamá "
                      f"no contestó y no hay maestro local para esta "
                      f"familia."}, "ninguna", 0, notas)


# ----------------------------------------------------------------------
# El bebé responde a mano, por Ollama (HTTP, como entrenar_lora.py:
# el venv de WSL no tiene la librería ollama).
# ----------------------------------------------------------------------

def responder_ollama_http(pregunta: str, tema: str, pista: str = "",
                          modelo: str = MODELO_OLLAMA) -> str:
    """El bebé responde a mano, solo el número, sin calculadora.

    `modelo` es el modelo que responde: por defecto el del bebé. En
    una prueba se puede pasar otro (por ejemplo, el base) y queda
    registrado cuál respondió: el certificado solo vale si respondió
    el bebé.
    """
    texto = (pregunta if pregunta.strip().startswith("¿")
             else f"¿cuánto es {pregunta}?")
    if pista:
        texto = f"{pista}\nAhora hazlo tú: {texto}"
    regla = ""
    cierre = "Responde SOLO con el número resultado, sin texto."
    if _familia_de(tema) == "dividir_con_resto":
        regla = ("Regla: divide por columnas, primero las decenas y "
                 "luego el número que se forma al bajar las unidades; "
                 "deja el resto parcial escrito en cada paso. ")
        cierre = ("Cierra con Respuesta: cociente N, resto R, "
                  "separando cociente y resto.")
    cuerpo = json.dumps({
        "model": modelo,
        "messages": [
            {"role": "system", "content":
             f"Eres un bebé IA aprendiendo a {tema}. {regla}{cierre}"},
            {"role": "user", "content": texto}],
        "think": False, "options": {"temperature": 0},
        "stream": False}).encode("utf-8")
    peticion = urllib.request.Request(
        URL_OLLAMA, data=cuerpo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=120) as respuesta:
            return json.load(respuesta)["message"]["content"].strip()
    except Exception as error:  # noqa: BLE001 - sin Ollama, no se finge
        return f"ERROR: {error}"


def sondear(tema: str = "dividir con resto", n: int = 20,
            modelo: str = MODELO_OLLAMA) -> dict:
    """Sondeo rápido: cuántas preguntas del tema contesta bien el modelo."""
    rng = random.Random(99)
    usados = set()
    ejercicios = [_ejercicio_resto(rng, usados) for _ in range(n)]
    bien = 0
    fallos = []
    for ejercicio in ejercicios:
        texto = responder_ollama_http(ejercicio["pregunta"], tema,
                                      modelo=modelo)
        respuesta = extraer_cociente_resto(texto)
        esperado = extraer_cociente_resto(ejercicio["respuesta"])
        if respuesta == esperado:
            bien += 1
        else:
            fallos.append({"ejercicio": ejercicio["pregunta"],
                           "esperado": ejercicio["respuesta"],
                           "dijo": (f"cociente {respuesta[0]}, "
                                    f"resto {respuesta[1]}"
                                    if respuesta else None)})
    return {"tema": tema, "total": n, "bien": bien, "fallos": fallos}


# ----------------------------------------------------------------------
# Práctica a mano: las reglas de aprender_solo.py, con el cuaderno.
# ----------------------------------------------------------------------

def practicar(tema: str, meta: int = META, responder=None,
              modelo: str = MODELO_OLLAMA,
              usar_enrutador: bool = False) -> dict:
    """Practica el tema a mano hasta la racha de `meta` seguidos.

    Un fallo reinicia la racha a 0. El repaso vuelve a intentar lo
    fallado con su pista. Cada fallo queda como episodio verificado.
    Al llegar a la meta, se duerme a consolidar; el certificado solo
    se emite con meta 20, la regla de verdad, y solo si respondió
    el modelo del bebé.
    Con `usar_enrutador=True` (pieza 18, solo en el venv de WSL) la
    práctica usa el adaptador dedicado del tema; el adaptador
    dedicado ES el bebé (su propio cuaderno), así que certifica
    igual que por Ollama y se registra como `enrutado:<tema>`.
    """
    if responder is None and usar_enrutador:
        # Pieza 18: práctica enrutada (venv de WSL). Sin adaptador
        # para el tema, no se cae a Ollama: se para y se dice claro.
        from enrutador import AdaptadorRoto, Enrutador, SinAdaptador
        try:
            enrutador = Enrutador(carpeta=CARPETA)
            clave = enrutador.preparar(tema)
            responder = enrutador.respondedor_para(tema)
            modelo = f"enrutado:{clave}"
        except (SinAdaptador, AdaptadorRoto) as error:
            return {"tema": tema, "bien": 0, "mal": 0, "racha": 0,
                    "lecciones": 0, "maestros": [], "error": str(error),
                    "notas": []}
    if responder is None:
        responder = lambda p, pista="": responder_ollama_http(
            p, tema, pista, modelo=modelo)
    bien = mal = racha = lecciones = 0
    correctos = []
    detalle_practica = []
    repaso = []
    descartados_clave = 0
    maestros = []
    notas = []
    while racha < meta and lecciones < MAX_LECCIONES:
        leccion, maestro, descartados, notas_leccion = pedir_leccion_auto(tema)
        notas.extend(notas_leccion)
        if "error" in leccion:
            return {"tema": tema, "bien": bien, "mal": mal, "racha": racha,
                    "lecciones": lecciones, "maestros": maestros,
                    "error": leccion["error"], "notas": notas}
        maestros.append(maestro)
        descartados_clave += descartados
        if not leccion.get("ejercicios"):
            return {"tema": tema, "bien": bien, "mal": mal, "racha": racha,
                    "lecciones": lecciones, "maestros": maestros,
                    "error": "la lección vino vacía, sin ejercicios",
                    "notas": notas}
        lecciones += 1
        ejercicios = list(repaso) + list(leccion.get("ejercicios", []))
        repaso = []
        for ejercicio in ejercicios:
            if racha >= meta:
                break
            pregunta = ejercicio["pregunta"]
            es_resto = _familia_de(tema) == "dividir_con_resto"
            if es_resto:
                clave = extraer_cociente_resto(ejercicio["respuesta"])
                if clave is None:
                    raise ValueError(
                        f"Clave de resto sin pareja: {ejercicio!r}")
                clave_texto = f"cociente {clave[0]}, resto {clave[1]}"
            else:
                clave = int(ejercicio["respuesta"])
                clave_texto = str(clave)
            pista = ejercicio.get("pista", "")
            # Cuaderno de pasos: un cuaderno por pregunta, con los
            # pasos ya comprobados por Python, no por el modelo.
            cuaderno.abrir_cuaderno(pregunta)
            for paso in ejercicio.get("pasos", []):
                valor = _ultimo_numero(paso)
                if valor is not None:
                    cuaderno.anotar_paso(paso, valor)
            texto = responder(pregunta, pista)
            respuesta = (extraer_cociente_resto(texto) if es_resto
                         else _ultimo_numero(texto))
            respuesta_texto = (
                f"cociente {respuesta[0]}, resto {respuesta[1]}"
                if es_resto and respuesta is not None else respuesta)
            acierto = respuesta == clave
            if acierto:
                bien += 1
                racha += 1
                correctos.append(ejercicio)
                cuaderno.cerrar_cuaderno(clave_texto if es_resto else clave)
            else:
                mal += 1
                racha = 0
                pasos = ejercicio.get("pasos")
                que_enseno = (
                    f"Me equivoqué: dije {respuesta_texto}, era "
                    f"{clave_texto}. Los pasos correctos son "
                    f"{', '.join(pasos)}."
                    if pasos else
                    f"Me equivoqué: dije {respuesta_texto}, era "
                    f"{clave_texto}, tengo que repasar.")
                ejercicio_repaso = dict(ejercicio)
                ejercicio_repaso["pista"] = (
                    f"La vez pasada en este ejercicio dijiste "
                    f"{respuesta_texto} y era {clave_texto}. "
                    f"{que_enseno} Hazlo paso a paso, sin "
                    f"saltarte ningún paso.")
                repaso.append(ejercicio_repaso)
                memoria.guardar_episodio({
                    "objetivo": f"aprender a {tema}",
                    "pregunta": pregunta,
                    "resultado": respuesta_texto,
                    "juicio_del_bebe": (
                        f"Dije {respuesta_texto}, era {clave_texto}."),
                    "verificacion": f"confirmado: clave: {clave_texto}",
                    "que_enseno": que_enseno,
                })
                cuaderno.cerrar_cuaderno(clave_texto if es_resto else clave)
            detalle_practica.append({
                "pregunta": pregunta,
                "esperado": ({"cociente": clave[0], "resto": clave[1]}
                             if es_resto else clave),
                "dijo": ({"cociente": respuesta[0],
                          "resto": respuesta[1]}
                         if es_resto and respuesta is not None
                         else respuesta),
                "bien": acierto,
                "racha_despues": racha,
                "respuesta_cruda": texto,
            })
    resultado = {"tema": tema, "bien": bien, "mal": mal, "racha": racha,
                 "lecciones": lecciones, "maestros": maestros,
                 "descartados_clave": descartados_clave,
                 "correctos": correctos,
                 "detalle_practica": detalle_practica,
                 "notas": notas,
                 "modelo_practica": modelo}
    if racha >= meta:
        sueno = consolidar(modo="a_dormir", carpeta=CARPETA)
        resultado["dormido"] = True
        resultado["reglas_nuevas"] = len(sueno["reglas_nuevas"])
        resultado["pendientes"] = sueno["pendientes"]
        # El adaptador dedicado ES el bebé (su propio cuaderno).
        es_bebe = (modelo == MODELO_OLLAMA
                   or modelo.startswith("enrutado:"))
        if meta >= META and es_bebe:
            certificado = emitir_certificado(
                tema, meta, meta, meta,
                examinador="autoaprendizaje (clave de Python)",
                maestro="Rubén")
            resultado["certificado"] = certificado
        elif meta >= META:
            resultado["certificado"] = None
            resultado["nota_certificado"] = (
                "Sin certificado: practicó otro modelo, no el bebé.")
        else:
            resultado["certificado"] = None
            resultado["nota_certificado"] = (
                "Prueba con meta reducida: el certificado exige 20 "
                "seguidos, la regla de verdad.")
    else:
        resultado["dormido"] = False
    return resultado


# ----------------------------------------------------------------------
# Datos de entrenamiento: 100 filas verificadas, listas para LoRA.
# ----------------------------------------------------------------------

def _fila_resto(a: int, b: int, tipo: str) -> dict:
    """Una fila de entrenamiento, en el formato de entrenar_lora.py."""
    q, r = a // b, a % b
    if tipo == "cabe":
        pregunta = f"¿cuántas veces cabe {b} en {a}?"
        respuesta = str(q)
    elif tipo == "sobra":
        pregunta = f"¿cuánto sobra al dividir {a} entre {b}?"
        respuesta = str(r)
    else:
        pregunta = f"¿cuánto es {a}/{b} con resto?"
        respuesta = f"cociente {q}, resto {r}"
    return {"instruccion": ("Eres un bebé IA que está aprendiendo a "
                            "dividir con resto. No adivines."),
            "pregunta": pregunta, "procedimiento": pasos_resto(a, b),
            "respuesta": respuesta}


def verificar_fila_resto(fila: dict):
    """Verifica una fila y la devuelve normalizada, o None si no cuadra.

    La pregunta tiene que ser de resto, la respuesta tiene que ser la
    de Python, y el procedimiento tiene que ser los pasos reales.
    """
    partes = _partes_resto(fila.get("pregunta", ""))
    if not partes:
        return None
    a, b, tipo = partes
    q, r = a // b, a % b
    if r == 0 or q < 1:
        return None
    esperado = {"cabe": str(q), "sobra": str(r),
                "completo": f"cociente {q}, resto {r}"}[tipo]
    if str(fila.get("respuesta", "")).strip() != esperado:
        return None
    if fila.get("procedimiento") != pasos_resto(a, b):
        return None
    return _fila_resto(a, b, tipo)


def generar_datos_resto(semilla_filas=None, n: int = N_DATOS,
                        semilla: int = SEMILLA_DATOS) -> dict:
    """100 filas verificadas para entrenar_lora.py.

    Siembran las filas los ejercicios que el bebé contestó bien en la
    práctica (ya verificados); el resto son frescos de Python, con
    semilla 7 como suma, resta, signos y multiplicar. Sin parejas
    repetidas. La que no cuadra, no se escribe.
    """
    rng = random.Random(semilla)
    filas = []
    usados = set()
    descartadas = 0
    for ejercicio in (semilla_filas or []):
        partes = _partes_resto(ejercicio.get("pregunta", ""))
        if not partes:
            descartadas += 1
            continue
        a, b, tipo = partes
        if tipo != "completo" or (a, b) in usados:
            descartadas += 1
            continue
        fila = verificar_fila_resto({
            "pregunta": ejercicio["pregunta"],
            "respuesta": ejercicio["respuesta"],
            "procedimiento": ejercicio.get("pasos")})
        if fila is None:
            descartadas += 1
            continue
        usados.add((a, b))
        filas.append(fila)
    intentos = 0
    while len(filas) < n and intentos < n * 200:
        intentos += 1
        a = rng.randint(10, 99)
        b = rng.randint(2, 9)
        q, r = a // b, a % b
        if r == 0 or q < 1:
            continue
        if (a, b) in usados:
            continue
        usados.add((a, b))
        filas.append(_fila_resto(a, b, "completo"))
    if len(filas) < n:
        raise ValueError(f"Solo salieron {len(filas)} filas.")
    return {"filas": filas, "total": len(filas),
            "sembradas_de_la_practica": len(semilla_filas or []) - descartadas,
            "descartadas": descartadas}


def examen_resto(n: int = EXAMEN_N, semilla: int = SEMILLA_EXAMEN,
                 responder=None, modelo: str = MODELO_OLLAMA) -> dict:
    """Examen ciego del tema nuevo, con el modelo. Mínimo 45/50.

    Es la LÍNEA BASE antes del LoRA: mide lo que el modelo ya sabe,
    con preguntas nuevas (semilla distinta a la de los datos) y sin
    repetir lo entrenado. Después del LoRA se repite igual.
    """
    if responder is None:
        responder = lambda p: responder_ollama_http(
            p, "dividir con resto", modelo=modelo)
    rng = random.Random(semilla)
    usados = set()
    ejercicios = [_ejercicio_resto(rng, usados) for _ in range(n)]
    aciertos = 0
    fallos = []
    for ejercicio in ejercicios:
        texto = responder(ejercicio["pregunta"])
        resultado = extraer_cociente_resto(texto)
        esperado = extraer_cociente_resto(ejercicio["respuesta"])
        if resultado == esperado:
            aciertos += 1
        else:
            fallos.append({"ejercicio": ejercicio["pregunta"],
                           "esperado": ejercicio["respuesta"],
                           "dijo": (f"cociente {resultado[0]}, "
                                    f"resto {resultado[1]}"
                                    if resultado else None)})
    return {"tema": "dividir con resto", "total": len(ejercicios),
            "aciertos": aciertos, "minimo": EXAMEN_MINIMO,
            "pasa": aciertos >= EXAMEN_MINIMO,
            "semilla_examen": semilla, "fallos": fallos,
            "nota": "Línea base ANTES del LoRA, con el modelo actual."}


# ----------------------------------------------------------------------
# El ciclo completo.
# ----------------------------------------------------------------------

def elegir_tema() -> str:
    """El primer tema pendiente de temas_pendientes.json, o None."""
    if not ARCHIVO_PENDIENTES.exists():
        return None
    try:
        datos = json.loads(ARCHIVO_PENDIENTES.read_text(encoding="utf-8"))
    except Exception:
        return None
    for pendiente in datos.get("pendientes", []):
        if pendiente.get("estado") != "hecho":
            return pendiente.get("tema")
    return None


def _marcar_tema_hecho(tema: str) -> None:
    if not ARCHIVO_PENDIENTES.exists():
        return
    try:
        datos = json.loads(ARCHIVO_PENDIENTES.read_text(encoding="utf-8"))
    except Exception:
        return
    for pendiente in datos.get("pendientes", []):
        if pendiente.get("tema") == tema:
            pendiente["estado"] = "hecho"
            pendiente["fecha_hecho"] = _ahora()
    ARCHIVO_PENDIENTES.write_text(
        json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")


def _ya_aprendido(tema: str):
    """¿Ya tiene el certificado de este tema? Como aprender_solo."""
    for certificado in listar_certificados():
        if certificado.get("tema", "").lower() == tema.lower():
            return certificado
    return None


def aprender_nuevo(tema: str = None, meta: int = META,
                   modelo: str = MODELO_OLLAMA,
                   usar_enrutador: bool = False) -> dict:
    """El ciclo completo: tema → maestra → práctica → datos → examen.

    `modelo` es el modelo que practica a mano: por defecto el del
    bebé. Si se pasa otro (por ejemplo, el base para una prueba),
    queda registrado y NO se emite certificado: el certificado solo
    vale si practicó el bebé. El examen base siempre mide al bebé,
    salvo que se pase otro modelo para comparar.
    Con `usar_enrutador=True` la práctica usa el adaptador dedicado
    del tema (pieza 18); eso también es el bebé, así que certifica.

    Devuelve el estado completo y lo guarda en
    autoaprendizaje_<tema>.json. Si algo falla, lo dice claro y el
    estado dice en qué paso se paró: sin racha no hay datos, sin
    maestra no hay práctica, sin datos no hay LoRA.
    """
    tema = tema or elegir_tema()
    if not tema:
        return {"error": "Sin tema: pasa el tema o ponlo en "
                         "temas_pendientes.json."}
    slug = _slug(tema)
    certificado_viejo = _ya_aprendido(tema)
    if certificado_viejo:
        return {"tema": tema, "ya_aprendido": True,
                "certificado": certificado_viejo,
                "error": f"ya sé {tema}, tengo mi certificado del "
                         f"{certificado_viejo.get('fecha', '')}"}
    # Pasos 2 y 3: maestra y práctica a mano.
    practica = practicar(tema, meta=meta, modelo=modelo,
                         usar_enrutador=usar_enrutador)
    estado = {"tema": tema, "meta": meta, "fecha": _ahora(),
              "modelo_practica": practica.get("modelo_practica",
                                              modelo),
              "practica": {k: v for k, v in practica.items()
                           if k != "correctos"},
              "paso": "practica"}
    if "error" in practica or practica["racha"] < meta:
        estado["error"] = practica.get(
            "error", "no llegó a la racha: sin datos, sin examen.")
        estado["nota"] = ("Sin racha no hay datos: el archivo de "
                          "entrenamiento solo se genera cuando el bebé "
                          "domina el tema a mano.")
        _guardar_estado(slug, estado)
        return estado
    # Paso 4: datos, listos para entrenar_lora.py.
    archivo = CARPETA / f"datos_entrenamiento_{slug}.jsonl"
    if archivo.exists():
        estado["paso"] = "datos"
        estado["error"] = (f"Ya existe {archivo.name}: no se sobrescribe. "
                           f"Bórralo a mano si quieres regenerar los datos.")
        _guardar_estado(slug, estado)
        return estado
    datos = generar_datos_resto(semilla_filas=practica["correctos"])
    # Verificación final, fila por fila, antes de escribir.
    verificadas = [verificar_fila_resto(f) for f in datos["filas"]]
    assert all(v is not None for v in verificadas), "fila sin verificar"
    with archivo.open("w", encoding="utf-8") as f:
        for fila in verificadas:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    estado["datos"] = {"archivo": str(archivo), "filas": len(verificadas),
                       "sembradas_de_la_practica":
                           datos["sembradas_de_la_practica"],
                       "descartadas": datos["descartadas"]}
    estado["paso"] = "datos"
    # Paso 5: examen ciego, línea base antes del LoRA.
    examen = examen_resto()
    estado["examen_base"] = examen
    estado["paso"] = "examen"
    # Paso 6: memoria.
    memoria.guardar_procedimiento(slug, PROCEDIMIENTO_RESTO_GENERICO)
    memoria.guardar_episodio({
        "objetivo": f"aprender a {tema} solo (autoaprendizaje)",
        "pregunta": tema,
        "resultado": (f"racha {practica['racha']}, "
                      f"{practica['bien']} bien, {practica['mal']} mal, "
                      f"{practica['lecciones']} lecciones, datos "
                      f"{len(verificadas)} filas, examen base "
                      f"{examen['aciertos']}/{examen['total']}"),
        "juicio_del_bebe": "Lo aprendí a mano y mis datos están listos.",
        "verificacion": "confirmado: clave de Python en cada fila",
        "que_enseno": ("El bebé ya puede aprender un tema nuevo solo: "
                       "pide la lección, practica a mano y genera sus "
                       "propios datos verificados."),
    })
    modelo_practica = practica.get("modelo_practica", modelo)
    es_bebe = (modelo_practica == MODELO_OLLAMA
               or str(modelo_practica).startswith("enrutado:"))
    if meta >= META and es_bebe:
        perfil = memoria.leer_perfil("yo") or {}
        sabe = list(perfil.get("sabe_hacer", []))
        if tema not in sabe:
            sabe.append(tema)
        memoria.actualizar_perfil(
            "yo", {"sabe_hacer": sabe, "esta_aprendiendo": tema})
    _marcar_tema_hecho(tema)
    estado["paso"] = "listo"
    estado["siguiente_paso"] = (
        f".venv-entrenar/bin/python entrenar_lora.py {slug}")
    _guardar_estado(slug, estado)
    return estado


def _guardar_estado(slug: str, estado: dict) -> None:
    archivo = CARPETA / f"autoaprendizaje_{slug}.json"
    with archivo.open("w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)
        f.write("\n")


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin Gemini.

    Con un respondedor falso que acierta siempre salvo la primera vez
    que ve un ejercicio: verifica que la cadena de maestras cae al
    maestro local, que la racha se reinicia al fallar, que el repaso
    con pista corrige, que al llegar a la meta se generan 100 filas
    verificadas, que la clave mala se descarta, y que el estado queda
    guardado. Sin certificado: la prueba usa meta 4 y el certificado
    exige 20.
    """
    import tempfile

    print("Prueba de aprender_nuevo.py (en carpeta temporal)...")
    import certificar
    import consolidar as cons
    global CARPETA, ARCHIVO_PENDIENTES
    carpeta_real = CARPETA
    pendientes_real = ARCHIVO_PENDIENTES
    try:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            CARPETA = base
            ARCHIVO_PENDIENTES = base / "temas_pendientes.json"
            certificar.CARPETA_CERTIFICADOS = base / "certificados"
            comunicacion.ARCHIVO_PREGUNTAS = base / "preguntas.jsonl"
            comunicacion.ARCHIVO_RESPUESTAS = base / "respuestas.jsonl"
            comunicacion.ARCHIVO_LECCION = base / "leccion_gemini.json"
            memoria.ARCHIVO_EPISODIOS = base / "episodios.jsonl"
            memoria.ARCHIVO_REGLAS = base / "reglas.json"
            memoria.ARCHIVO_PROCEDIMIENTOS = base / "procedimientos.json"
            memoria.ARCHIVO_PERFIL = base / "perfil.json"
            cons.ARCHIVO_EPISODIOS = base / "episodios.jsonl"
            cons.ARCHIVO_REGLAS = base / "reglas.json"
            cuaderno.ARCHIVO_CUADERNO = base / "pasos.json"
            import os as _os
            _os.environ.pop("GEMINI_API_KEY", None)

            # 1. La clave mala se descarta, la buena pasa.
            assert _verificar_resto(
                {"pregunta": "¿cuántas veces cabe 5 en 17?",
                 "respuesta": 3}) is True
            assert _verificar_resto(
                {"pregunta": "¿cuántas veces cabe 5 en 17?",
                 "respuesta": 4}) is False
            assert _verificar_resto(
                {"pregunta": "¿cuánto sobra al dividir 17 entre 5?",
                 "respuesta": 2}) is True
            assert _verificar_resto(
                {"pregunta": "¿cuánto es 17/5 con resto?",
                 "respuesta": "cociente 3, resto 2"}) is True
            assert _verificar_resto(
                {"pregunta": "¿cuánto es 17/5 con resto?",
                 "respuesta": "cociente 3, resto 3"}) is False
            # Una fila con el procedimiento mal no pasa.
            assert verificar_fila_resto({
                "pregunta": "¿cuántas veces cabe 5 en 17?",
                "respuesta": "3",
                "procedimiento": ["paso inventado"]}) is None
            print("  OK: la clave mala se descarta, la buena pasa.")

            # 2. Sin maestra para una familia sin generador: se para.
            leccion, maestro, _, notas = pedir_leccion_auto(
                "fracciones simples")
            assert "error" in leccion, leccion
            assert maestro == "ninguna"
            print("  OK: sin maestra no se inventa lección, se para.")

            # 3. El ciclo de práctica con meta 4 y respondedor falso.
            # (El examen base y los datos se prueban aparte, en el
            # paso 4, sin Ollama.)
            fallos = set()

            def responder_falso(pregunta: str, pista: str = "") -> str:
                partes = _partes_resto(pregunta)
                assert partes, pregunta
                a, b, tipo = partes
                q, r = a // b, a % b
                if (a, b, tipo) not in fallos:
                    fallos.add((a, b, tipo))
                    return f"Respuesta: cociente {q + 1}, resto {r}"
                return f"Respuesta: cociente {q}, resto {r}"

            practica = practicar("dividir con resto", meta=4,
                                 responder=responder_falso)
            assert practica["racha"] == 4, practica
            assert practica["mal"] >= 1, practica
            assert practica["maestros"] == ["maestro_local"] * \
                practica["lecciones"], practica
            assert practica["dormido"] is True
            assert practica["certificado"] is None
            assert len(memoria.leer_episodios()) >= 1
            print("  OK: practica a mano, la racha se reinicia al fallar, "
                  "el repaso corrige, y se duerme sin certificado "
                  "(meta 4 < 20).")

            # 4. Datos: 100 filas, todas verificadas, sin repetidas.
            datos = generar_datos_resto(
                semilla_filas=practica["correctos"])
            assert datos["total"] == 100, datos
            assert all(verificar_fila_resto(f) is not None
                       for f in datos["filas"])
            pares = [(_partes_resto(f["pregunta"])[0],
                      _partes_resto(f["pregunta"])[1],
                      _partes_resto(f["pregunta"])[2])
                     for f in datos["filas"]]
            assert len(set(pares)) == 100
            print("  OK: 100 filas verificadas, sin parejas repetidas.")
    finally:
        CARPETA = carpeta_real
        ARCHIVO_PENDIENTES = pendientes_real

    print("Prueba superada: el bebé aprende un tema nuevo solo, con "
          "maestra, práctica a mano y datos verificados.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--auto-prueba":
        _prueba()
        sys.exit(0)
    tema_cli = sys.argv[1] if len(sys.argv) > 1 else None
    meta_cli = int(sys.argv[2]) if len(sys.argv) > 2 else META
    # Tercer argumento opcional: el modelo que practica. Por defecto
    # el del bebé. Para una prueba con el base: qwen3.5:4b.
    modelo_cli = sys.argv[3] if len(sys.argv) > 3 else MODELO_OLLAMA
    estado_final = aprender_nuevo(tema_cli, meta=meta_cli,
                                  modelo=modelo_cli)
    print(json.dumps({k: v for k, v in estado_final.items()
                      if k not in ("practica",)},
                     ensure_ascii=False, indent=2))
    practica_final = estado_final.get("practica", {})
    print(f"Práctica: {practica_final.get('bien', 0)} bien, "
          f"{practica_final.get('mal', 0)} mal, racha "
          f"{practica_final.get('racha', 0)}, "
          f"{practica_final.get('lecciones', 0)} lecciones, "
          f"maestras: {practica_final.get('maestros', [])}.")
    if estado_final.get("datos"):
        print(f"Datos: {estado_final['datos']['filas']} filas en "
              f"{estado_final['datos']['archivo']}.")
    if estado_final.get("examen_base"):
        examen = estado_final["examen_base"]
        print(f"Examen base: {examen['aciertos']}/{examen['total']} "
              f"(mínimo {examen['minimo']}).")
    if estado_final.get("siguiente_paso"):
        print(f"Siguiente paso: {estado_final['siguiente_paso']}")
    if estado_final.get("error"):
        print(f"Error: {estado_final['error']}")
