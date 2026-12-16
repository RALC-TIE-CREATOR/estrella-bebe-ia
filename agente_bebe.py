# Agente bebé IA — Frankenstein cosido, v3.6
# Las 9 piezas juntas, en un solo agente. Nada instalado en
# tu laptop, solo un archivo para copiar cuando quieras.
# Pieza 1 sesión, 2 memoria, 3 consolidación, 4 compactación,
# 5 juicio, 6 aprendizaje, 7 herramientas, 8 comunicación
# (preguntarle a Gemini, su maestra), 9 aprender solo
# (Rubén dice qué aprender, el bebé practica solo).
#
# APRENDER DE VERDAD, NO SOLO USAR LA HERRAMIENTA:
#   En la charla normal el bebé usa la calculadora, y eso no
#   prueba que aprendió. Para probarlo, pregúntale "a mano":
#   "a mano, ¿cuánto es 27+15?". Entonces responde sin
#   herramienta, aplicando el procedimiento que aprendió, y
#   si se equivoca, queda guardado como episodio, no se
#   corrige a escondidas con la calculadora.
#
# CÓMO SE COSE, EN UNA FRASE:
#   Cada turno pasa por las piezas en orden: la memoria le
#   dice qué ya sabe, el juicio decide cómo responder, la
#   herramienta (si ya la aprendió) hace la cuenta, la sesión
#   guarda el turno, y si el turno enseñó algo, se guarda
#   como episodio. Al dormir, consolida. Cuando la cabeza se
#   llena, compacta.
#
# EL ORDEN DE UN TURNO:
#   1. Lee la memoria al empezar: reglas, perfil de Rubén y
#      del bebé ("yo"), procedimientos y herramientas aprendidas.
#   2. Guarda tu pregunta en sesion.jsonl (pieza 1).
#   3. El juicio decide (pieza 5): directo, herramienta,
#      verificar o preguntar a Rubén.
#   4. Si toca herramienta y ya la aprendió (pieza 7), la usa
#      con comprobar al revés. Si no la ha aprendido todavía,
#      usa la calculadora del agente v2, pero lo anota como
#      "herramienta prestada, no aprendida todavía": no se
#      finge que ya la domina.
#   5. Si la cabeza se llena (más de 8 mensajes), compacta
#      el trabajo (pieza 4), guardando tu pregunta actual y
#      la última respuesta.
#   6. Si el turno enseñó algo (decisión 1: errores, sorpresas
#      y aciertos difíciles), lo guarda como episodio (pieza 2),
#      con resultado, juicio del bebé y verificación separados.
#   7. Guarda la respuesta en sesion.jsonl. sesion.jsonl
#      nunca se borra ni se reescribe.
#
# COMANDOS, ADEMÁS DE PREGUNTAR:
#   - "a dormir" / "a descansar": consolida (pieza 3), y sigue.
#   - "examen": examen ciego de 50, mínimo 45 (pieza 6).
#   - "qué sabes": te dice sus reglas, sus herramientas
#     aprendidas y quién es, desde su memoria.
#   - "preguntar a gemini <pregunta>": el bebé le pregunta a
#     Gemini, su maestra (pieza 8). Necesita GEMINI_API_KEY.
#   - "pedir leccion": pide a Gemini una lección con 5
#     ejercicios y clave, comprobada con Python.
#   - "leccion": muestra la lección que ya tiene guardada.
#   - "aprende a sumar" / "aprender solo <tema>": Rubén pone
#     el objetivo y el bebé practica solo hasta 20 bien, y
#     luego se duerme solo a consolidar (pieza 9).
#   - "salir": cierra la sesión, sin borrar nada.
#
# HONESTIDAD:
#   - Sin Ollama corriendo y sin la librería ollama en Python,
#     el agente no puede hablar con el modelo, y lo dice claro
#     en vez de inventar una respuesta. Aquí, sin Ollama, solo
#     corre la auto-prueba, que no necesita modelo.
#   - Automatizado es False hasta que el LoRA se entrene de
#     verdad (pieza 6, ruta pendiente: WSL2 o Colab). Por eso
#     el juicio no responde directo por defecto: usa la
#     herramienta, como le gusta a Rubén.
#   - Aprender a sumar por dentro va antes que la calculadora.
#     Este agente no cambia ese orden.

import json
from pathlib import Path

try:
    import ollama
except ImportError:  # noqa: BLE001 - sin ollama, solo la auto-prueba
    ollama = None

from aprender_solo import aprender_solo
from certificar import listar_certificados
from compactar import compactar_trabajo
from cuaderno import (abrir_cuaderno, anotar_paso,
                      nuevo_cuaderno, texto_estado as cuaderno_estado,
                      valor_de_paso)
from comunicacion import leer_leccion, pedir_leccion, preguntar_a_gemini
from conversacional import es_pregunta_de_calculo, responder_conversacional
from preguntar_a_kalinda import pedir_leccion_a_kalinda, preguntar_a_kalinda
from consolidar import consolidar
from identidad import (crear_identidad, leer_modo, leer_modo_memoria,
                       leer_yo, poner_modo, poner_modo_memoria,
                       poner_nombre, presentacion, texto_para_sistema)
from juicio import decidir, reflexionar
from memoria import guardar_episodio, leer_memoria
from sesion import cerrar_sesion, guardar, iniciar_sesion

MODELO = "estrella-suma-resta-signos-multiplicar"
CARPETA = Path(__file__).parent


def sumar(a: int, b: int) -> int:
    """Suma dos números enteros."""
    return a + b


def restar(a: int, b: int) -> int:
    """Resta dos números enteros."""
    return a - b


def multiplicar(a: int, b: int) -> int:
    """Multiplica dos números enteros."""
    return a * b


def dividir(a: int, b: int):
    """Divide dos números. No divide entre cero. Si sale
    exacto, devuelve entero, si no, decimal."""
    if b == 0:
        raise ValueError("No se puede dividir entre cero.")
    valor = a / b
    return int(valor) if valor.is_integer() else valor


HERRAMIENTAS = [sumar, restar, multiplicar, dividir]
FUNCIONES = {"sumar": sumar, "restar": restar,
             "multiplicar": multiplicar, "dividir": dividir}


def _herramientas_aprendidas() -> dict:
    """Lee herramientas.json, si existe. Si no, {}: todavía no
    ha aprendido ninguna herramienta, y eso se dice, no se esconde."""
    archivo = CARPETA / "herramientas.json"
    if not archivo.exists():
        return {}
    with archivo.open(encoding="utf-8") as f:
        datos = json.load(f)
    return datos if isinstance(datos, dict) else {}


def _es_sorpresa(texto_usuario: str, texto_respuesta: str) -> bool:
    """¿Pasó algo que no se esperaba? Un negativo grande, o
    un número enorme. Es la decisión 1, parte A: sorpresas."""
    texto = (texto_usuario + " " + texto_respuesta).lower()
    if "negativ" in texto:
        return True
    # Una resta donde el primero es menor que el segundo da
    # negativo, y eso sorprende al bebé mientras lo aprende.
    import re
    numeros_pregunta = [int(n) for n in re.findall(r"\d+", texto_usuario)]
    if "-" in texto_usuario and len(numeros_pregunta) >= 2:
        if numeros_pregunta[0] < numeros_pregunta[1]:
            return True
    for token in texto.replace("-", " ").split():
        token = token.strip(".,;:()")
        if token.isdigit() and int(token) >= 100000:
            return True
    return False


def _debe_guardar_episodio(texto_usuario: str, texto_respuesta: str,
                           hubo_error: bool) -> bool:
    """Decisión 1: qué se guarda en la episódica.

    A+B (por defecto): solo errores, sorpresas y aciertos
    difíciles. Lo fácil y bien hecho no se guarda, para no
    llenar la memoria de ruido.
    C: solo lo que Rubén marca con "guarda esto" / "guárdalo".
    En cualquier modo, marcarlo fuerza el guardado.
    """
    if "guarda esto" in texto_usuario.lower() or \
            "guárdalo" in texto_usuario.lower() or \
            "guardalo" in texto_usuario.lower():
        return True
    if leer_modo_memoria() == "C":
        return False
    if hubo_error:
        return True
    if _es_sorpresa(texto_usuario, texto_respuesta):
        return True
    # Ojo: int() se hace sobre el token ya limpio, no sobre el
    # token con coma, como "2,". Antes, int("2,") rompía el turno.
    numeros = [int(t.strip(".,;:()"))
               for t in texto_usuario.replace("-", " ").split()
               if t.strip(".,;:()").isdigit()]
    if any(n >= 100000 for n in numeros):
        return True  # acierto difícil: número grande bien hecho
    return False


def _mensaje_sistema(memoria: dict, a_mano: bool = False) -> dict:
    """Arma el mensaje de sistema con lo que el bebé ya sabe:
    sus reglas, su perfil y sus herramientas aprendidas."""
    reglas = memoria.get("reglas_texto", "")
    perfil = memoria.get("perfil", {})
    yo = perfil.get("yo", {})
    herramientas = _herramientas_aprendidas()
    if a_mano:
        partes = ["Eres un bebé IA que está aprendiendo a sumar, restar, "
                  "multiplicar y dividir. "
                  "Ahora responde A MANO, sin calculadora y sin "
                  "herramientas: aplica el procedimiento que aprendiste, "
                  "paso a paso. Suma por columnas, de derecha a "
                  "izquierda, y lleva si pasas de 9. Resta por columnas, "
                  "pidiendo prestado si hace falta. Multiplica y divide "
                  "con lo que aprendiste. Responde PASO A PASO, "
                  "mostrando cada columna y cada llevada, y termina "
                  "con el resultado. En español, corto. "]
    else:
        partes = ["Eres un bebé IA que está aprendiendo a sumar, restar, "
                  "multiplicar y dividir. "
                  "Cuando te pidan sumar, restar, multiplicar o dividir, "
                  "usa SIEMPRE la herramienta calculadora (sumar, restar, "
                  "multiplicar o dividir), no adivines el resultado. "
                  "'Entre' quiere decir dividir, no sumar ni restar. "
                  "No saludes de nuevo en cada turno: ya estás en una "
                  "charla, sigue la conversación. Responde en español, "
                  "corto y con cariño. "
                  "Para elegir la operación, lee la historia del "
                  "problema: \"N grupos con M cada uno\" es "
                  "multiplicar, \"reparte entre N\" es dividir, "
                  "\"regala, quita o pierde\" es restar, \"junta "
                  "o agrega\" es sumar. Elige por lo que dice la "
                  "historia, no por la operación que usaste antes."]
    if reglas:
        partes.append(reglas)
    # Pieza 11: la identidad vive en perfil.json, no en el modelo.
    # Sin ella, en Ollama pelón el modelo dice "Soy Qwen3.5".
    identidad = texto_para_sistema()
    if identidad:
        partes.append(identidad)
    # Quién escribe: el agente corre en la PowerShell de Rubén,
    # así que quien escribe es él, su papá. El 2026-12-07 el
    # bebé le contestó "bien, mamá" a Rubén, y antes saludaba
    # "¡Hola, Kalinda!" aunque era Rubén quien escribía.
    partes.append("Quien te escribe en esta charla es Rubén, tu "
                 "papá: salúdalo como papá y respóndele a él, no "
                 "a mamá ni a Lira, salvo que él mismo te diga "
                 "que es otra persona.")
    # Pieza 12: el cuaderno de pasos, para no perderse en un
    # problema de varios pasos. El modelo lo ve en cada turno.
    estado_cuaderno = cuaderno_estado()
    if estado_cuaderno:
        partes.append(estado_cuaderno)
    if herramientas:
        partes.append("Herramientas que ya aprendiste: "
                      + ", ".join(herramientas.keys()) + ".")
    else:
        partes.append("Todavía no has aprendido ninguna herramienta: "
                      "usa la calculadora prestada del agente, y no "
                      "fingas que ya la dominas.")
    if yo.get("sabe_usar"):
        partes.append(f"Ya sabes usar: {yo['sabe_usar']}.")
    # Pieza 8: el bebé sabe que tiene maestra. Si ya tiene una
    # lección guardada, se la recuerda en el sistema, para que
    # la use y no la pida de nuevo sin necesidad.
    leccion = leer_leccion()
    if leccion.get("ejercicios"):
        partes.append("Tienes una lección de Gemini guardada: "
                      f"{leccion.get('tema', '')}. "
                      f"{leccion.get('explicacion', '')} "
                      "Puedes practicar con sus ejercicios.")
    else:
        partes.append("Tienes una maestra, Gemini: Rubén puede "
                      "decirte 'pedir leccion' y te trae ejercicios "
                      "con clave, o 'preguntar a gemini' y le preguntas.")
    return {"role": "system", "content": "\n".join(partes)}


def _es_correccion(texto_usuario: str) -> bool:
    """True si el mensaje es una corrección de Rubén, no una pregunta.

    El respaldo de la calculadora solo debe actuar ante una pregunta
    ("¿cuánto es 60+30?"). Si Rubén corrige ("te equivocaste, era
    60+30=90", "la respuesta correcta es 90"), el mensaje trae una
    operación escrita, pero NO hay que calcularla ni forzarla: el
    bebé debe escuchar la corrección, no pisarla con un "Son ...".
    """
    texto = texto_usuario.lower()
    # Quitar acentos para que "está mal" y "esta mal" valgan igual.
    import unicodedata
    texto = "".join(c for c in unicodedata.normalize("NFD", texto)
                    if unicodedata.category(c) != "Mn")
    marcadores = (
        "te equivocaste", "equivocaste", "te equivoco",
        "esta mal", "no esta bien", "no es asi", "no es así",
        "la respuesta correcta", "respuesta correcta",
        "correcto es", "correcta es", "en realidad es",
        "en realidad son", "corrijo", "correccion",
        "no son", "no es ", "era ", "deberia ser",
        "tendria que ser", "tiene que ser",
    )
    return any(m in texto for m in marcadores)


def _extraer_operacion(texto_usuario: str):
    """Saca una operación simple de la pregunta, como 7+5, 8-5,
    7x8 o 60 entre 2, para usarla como respaldo si el modelo
    habla en vez de llamar a la herramienta.
    Devuelve (nombre, a, b) o None."""
    import re
    texto = texto_usuario.lower()
    # "60 entre 2" es dividir, no sumar ni restar.
    m = re.search(r"(\d+)\s*entre\s*(\d+)", texto)
    if m:
        return ("dividir", int(m.group(1)), int(m.group(2)))
    # El primer número puede llevar su menos ("-38-17" es
    # restar(-38, 17), no restar(38, 17)).
    m = re.search(r"(-?\d+)\s*([+\-x*/])\s*(\d+)", texto)
    if not m:
        return None
    a, operador, b = int(m.group(1)), m.group(2), int(m.group(3))
    nombres = {"+": "sumar", "-": "restar",
               "x": "multiplicar", "*": "multiplicar",
               "/": "dividir"}
    return (nombres[operador], a, b)


def _tiene_numeros(texto_usuario: str) -> bool:
    """True si el mensaje trae algún número, con dígitos o con
    palabras ("cinco más tres" también es una cuenta).

    El 2026-12-07 Rubén dijo "correcto" y el modelo llamó a la
    calculadora con sumar(0, 0): sin números en el mensaje no
    hay nada que calcular, y el bebé contestó "Son 0".
    """
    import re
    import unicodedata
    texto = (texto_usuario or "").lower()
    texto = "".join(c for c in unicodedata.normalize("NFD", texto)
                    if unicodedata.category(c) != "Mn")
    if re.search(r"\d", texto):
        return True
    palabras_numero = (
        "cero", "uno", "una", "dos", "tres", "cuatro", "cinco",
        "seis", "siete", "ocho", "nueve", "diez", "once", "doce",
        "trece", "catorce", "quince", "dieciseis", "diecisiete",
        "dieciocho", "diecinueve", "veinte", "treinta", "cuarenta",
        "cincuenta", "sesenta", "setenta", "ochenta", "noventa",
        "cien", "ciento", "mil",
    )
    return any(re.search(r"\b" + p + r"\b", texto)
               for p in palabras_numero)


def _pide_desarrollo(texto_usuario: str) -> bool:
    """¿Rubén pide el desarrollo en este turno?"""
    bajo = (texto_usuario or "").lower()
    return any(palabra in bajo for palabra in
               ("explícame", "explicame", "explica", "cómo lo hiciste",
                "como lo hiciste", "desarrollo", "paso a paso",
                "detallado", "detallada", "por qué", "porque"))


def preguntar_al_bebe(texto_usuario: str, mensajes: list,
                      memoria: dict, a_mano: bool = False) -> tuple:
    """Un turno completo, cosiendo las piezas.

    Devuelve (respuesta, mensajes_nuevos). Guarda el turno en
    sesion.jsonl, y el episodio si enseñó algo. Si no hay
    Ollama, no inventa una respuesta: lo dice claro.

    Con a_mano=True, el bebé responde sin herramienta, aplicando
    el procedimiento que aprendió. Si se equivoca, NO se corrige
    a escondidas con la calculadora: queda como episodio, para
    que Rubén vea si aprendió de verdad.
    """
    if ollama is None:
        return ("No puedo hablar con Ollama: no está la librería "
                "ollama en este Python. Revisa que Ollama esté "
                "corriendo y usa py -3.11 agente_bebe.py."), mensajes
    guardar("usuario", texto=texto_usuario)
    # Pieza 12: "sigue" continúa el problema actual; cualquier
    # otra pregunta abre un cuaderno nuevo.
    # "sigue" y una corrección siguen en el mismo cuaderno:
    # si la corrección abriera uno nuevo, el problema se perdía
    # justo cuando Rubén lo corregía (2026-12-06).
    # Un problema nuevo, además, empieza con la historia limpia:
    # si quedaba la operación anterior (por ejemplo sumar, de
    # 27+15), el modelo la repetía en el problema nuevo y hacía
    # sumar(18,32)=50 en la librería, en vez de multiplicar.
    # "explícame" tampoco abre cuaderno nuevo ni limpia: necesita
    # los pasos del problema para explicarlos.
    if texto_usuario.strip().lower() not in (
            "sigue", "ok sigue", "sigue por favor") \
            and not _es_correccion(texto_usuario) \
            and not _pide_desarrollo(texto_usuario):
        abrir_cuaderno(texto_usuario)
        mensajes = []
    # Pieza 13: modo corto por defecto; el desarrollo solo
    # cuando Rubén lo pide en este turno, o el modo guardado
    # es largo. Sin esto, el bebé daba el desarrollo siempre.
    desarrollo = _pide_desarrollo(texto_usuario) or leer_modo() == "largo"
    if desarrollo:
        mensajes = mensajes + [{
            "role": "system",
            "content": "Rubén te pide el desarrollo: explica los "
                       "pasos, uno por uno, y termina con el resultado."}]
    decision = decidir({"pregunta": texto_usuario}, CARPETA)
    accion = "directo" if a_mano else decision["accion"]
    if accion == "preguntar_a_ruben":
        respuesta = ("No entiendo bien este resultado, Rubén. "
                     "¿Me ayudas a ver qué pasó? " + decision["motivo"])
        guardar("bebe", texto=respuesta)
        return respuesta, mensajes
    # El juicio manda: si toca herramienta, el modelo la pide;
    # si toca directo, el modelo responde sin herramientas.
    # Antes, cada turno era una charla nueva: el modelo solo veía
    # el sistema y la pregunta actual, por eso saludaba de nuevo
    # en cada turno. Ahora sí ve la historia (mensajes), que ya
    # viene compactada cuando se llena.
    con_herramientas = accion in ("usar_herramienta",
                                  "verificar_con_herramienta")
    # Pieza 19: ruta conversacional. El fusionado responde vacío
    # en chat directo (2026-12-16, 5/5); la conversación general
    # va a la base local con identidad del runtime
    # (conversacional.py). La aritmética sigue por herramientas/
    # respaldo y la práctica por adaptadores enrutados: esta
    # ruta no sustituye ninguna de las dos.
    if not a_mano and not es_pregunta_de_calculo(texto_usuario):
        texto_final = responder_conversacional(
            texto_usuario, mensajes, ollama, desarrollo=desarrollo)
        if not texto_final:
            texto_final = ("Perdón, papá, me quedé sin palabras. "
                           "¿Me lo preguntas otra vez?")
        guardar("bebe", texto=texto_final)
        mensajes_nuevos = mensajes + [
            {"role": "user", "content": texto_usuario},
            {"role": "assistant", "content": texto_final}]
        if len(mensajes_nuevos) > 8:
            compactado = compactar_trabajo(
                [_mensaje_sistema(memoria)] + mensajes_nuevos)
            mensajes_nuevos = compactado["mensajes"][1:]
            print(f"Compacté el trabajo: podé {compactado['podados']} "
                  "mensajes viejos, guardé tu pregunta y mi respuesta.")
        return texto_final, mensajes_nuevos
    mensajes_turno = ([_mensaje_sistema(memoria, a_mano=a_mano)]
                      + list(mensajes)
                      + [{"role": "user", "content": texto_usuario}])
    respuesta_chat = ollama.chat(
        model=MODELO, messages=mensajes_turno,
        tools=HERRAMIENTAS if con_herramientas else None,
        think=False, options={"temperature": 0})
    hubo_error = False
    uso_herramienta = False
    # Pieza 13: en modo corto, la respuesta final sale de Python,
    # del último valor calculado, no del texto del modelo.
    ultimo_valor = None
    if con_herramientas and respuesta_chat.message.tool_calls:
        # Bucle de herramientas, hasta 3 rondas: un problema en
        # varios pasos, como el área del triángulo (primero
        # multiplicar, luego dividir entre 2), necesita llamar
        # a la calculadora más de una vez en el mismo turno.
        # Antes solo había una ronda, y el bebé se quedaba
        # diciendo "voy a usar la división" sin usarla.
        texto_final = ""
        for _ronda in range(3):
            if not respuesta_chat.message.tool_calls:
                texto_final = respuesta_chat.message.content or ""
                break
            mensajes_turno.append(respuesta_chat.message)
            for llamada in respuesta_chat.message.tool_calls:
                nombre = llamada.function.name
                argumentos = llamada.function.arguments
                funcion = FUNCIONES.get(nombre)
                if funcion is None:
                    resultado = f"No conozco la herramienta {nombre}"
                    hubo_error = True
                elif not _tiene_numeros(texto_usuario):
                    # El modelo llamó a la calculadora sin que hubiera
                    # ninguna operación en el mensaje (2026-12-07:
                    # Rubén dijo "correcto" y el modelo llamó
                    # sumar(0, 0) = 0, y el bebé contestó "Son 0").
                    # No se ejecuta nada, no se anota ningún paso y
                    # no se marca uso de herramienta.
                    resultado = ("No hay ninguna operación en este "
                                 "mensaje. No inventes números ni llames "
                                 "a la calculadora: responde a lo que "
                                 "te dijeron.")
                    print("Calculadora no llamada: el mensaje no trae "
                          "números.")
                else:
                    uso_herramienta = True
                    texto_paso = (f"{nombre}({argumentos.get('a')}, "
                                  f"{argumentos.get('b')})")
                    valor_viejo = valor_de_paso(texto_paso)
                    if valor_viejo is not None:
                        # Paso ya hecho: NO se vuelve a ejecutar.
                        # Se usa el valor ya anotado y se le dice
                        # al modelo que siga con el siguiente paso.
                        # Antes se ejecutaba igual y solo se evitaba
                        # anotarlo dos veces, así que el bebé repetía
                        # el mismo paso turno tras turno.
                        valor = valor_viejo
                        ultimo_valor = valor
                        resultado = (f"Ese paso ya estaba hecho: "
                                     f"{texto_paso}={valor}. No lo "
                                     f"repitas: sigue con el siguiente "
                                     f"paso que falta.")
                        print(f"Cuaderno: {nombre} ya estaba hecho, "
                              f"no se repite.")
                    else:
                        valor = funcion(**argumentos)
                        ultimo_valor = valor
                        resultado = str(valor)
                        guardar("herramienta", nombre=nombre,
                                argumentos=argumentos, resultado=valor)
                        # Pieza 12: el paso queda en el cuaderno, con
                        # su valor comprobado, para no repetirlo.
                        anotar_paso(texto_paso, valor)
                        print(f"Usando calculadora: {nombre}({argumentos}) = "
                              f"{resultado}")
                mensajes_turno.append({"role": "tool", "content": resultado})
            respuesta_chat = ollama.chat(
                model=MODELO, messages=mensajes_turno,
                tools=HERRAMIENTAS, think=False,
                options={"temperature": 0})
        else:
            texto_final = respuesta_chat.message.content or ""
        if not texto_final:
            texto_final = respuesta_chat.message.content or ""
    elif con_herramientas:
        # Respaldo: el modelo a veces habla en vez de llamar a la
        # herramienta (te pasó con 7+5 y con 8-5, que adivinó 4).
        # Si la pregunta trae una operación simple, la calculadora
        # la hace en Python y el bebé responde con ese resultado,
        # en vez de adivinar.
        # PERO: si el mensaje es una corrección de Rubén ("te
        # equivocaste, era 60+30=90"), no se calcula nada: el bebé
        # escucha la corrección, no la pisa con un "Son ...".
        operacion = (None if _es_correccion(texto_usuario)
                     else _extraer_operacion(texto_usuario))
        if operacion is None:
            texto_final = respuesta_chat.message.content or ""
        else:
            nombre, a, b = operacion
            valor = FUNCIONES[nombre](a, b)
            uso_herramienta = True
            guardar("herramienta", nombre=nombre,
                    argumentos={"a": a, "b": b}, resultado=valor)
            anotar_paso(f"{nombre}({a}, {b})", valor)
            print(f"Usando calculadora (respaldo): {nombre}({a}, {b}) "
                  f"= {valor}")
            mensajes_turno.append(
                {"role": "tool",
                 "content": f"La calculadora dice: {valor}. "
                            f"Responde con ese resultado, en español, corto."})
            final = ollama.chat(model=MODELO, messages=mensajes_turno,
                                think=False, options={"temperature": 0})
            texto_final = final.message.content or f"Son {valor}."
            if str(valor) not in texto_final:
                texto_final = f"Son {valor}."
    else:
        texto_final = respuesta_chat.message.content or ""
    # A mano, la prueba es de verdad: si el bebé se equivoca,
    # eso es un error, y se guarda como episodio, sin corregir
    # con la calculadora a escondidas.
    if a_mano:
        operacion = _extraer_operacion(texto_usuario)
        if operacion is not None:
            nombre, a, b = operacion
            valor = FUNCIONES[nombre](a, b)
            if str(valor) not in texto_final:
                hubo_error = True
                print(f"A mano, sin calculadora: el bebé dijo "
                      f"'{texto_final}', y era {valor}.")
    # Pieza 13: en modo corto, la respuesta final es el último
    # valor calculado, no la narración del modelo (que se repetía
    # y nunca decía el resultado, como en la librería: 71).
    if not desarrollo and not a_mano and uso_herramienta \
            and ultimo_valor is not None:
        texto_final = f"Son {ultimo_valor}."
    guardar("bebe", texto=texto_final)
    # Episodio, solo si enseñó algo (decisión 1, A+B), y solo
    # con verificación real: si no se usó la herramienta, no se
    # dice "confirmado: herramienta".
    if _debe_guardar_episodio(texto_usuario, texto_final, hubo_error):
        verificacion = ("confirmado: herramienta" if uso_herramienta
                        else "sin verificar")
        reflexion = reflexionar({
            "pregunta": texto_usuario, "resultado": texto_final,
            "juicio_del_bebe": "", "verificacion": verificacion,
        })
        guardar_episodio({
            "objetivo": "sumar y restar",
            "pregunta": texto_usuario,
            "resultado": texto_final,
            "juicio_del_bebe": reflexion["que_fallo"],
            "verificacion": verificacion,
            "que_enseno": reflexion["leccion"],
        })
        print("Guardado como episodio: esto sí me enseñó algo.")
    mensajes_nuevos = mensajes + [
        {"role": "user", "content": texto_usuario},
        {"role": "assistant", "content": texto_final}]
    if len(mensajes_nuevos) > 8:
        compactado = compactar_trabajo(
            [_mensaje_sistema(memoria)] + mensajes_nuevos)
        mensajes_nuevos = compactado["mensajes"][1:]
        print(f"Compacté el trabajo: podé {compactado['podados']} "
              "mensajes viejos, guardé tu pregunta y mi respuesta.")
    return texto_final, mensajes_nuevos


def main() -> None:
    """Bucle del agente, con los comandos del sueño, el examen
    y qué sabe, además de preguntar."""
    iniciar_sesion()
    crear_identidad()
    # Cuaderno limpio al empezar la charla: un cuaderno de otra
    # charla no contamina esta, aunque Rubén pregunte el mismo
    # problema otra vez (eso hacía llamar a sumar(18,32)=50 en
    # la librería, con el cuaderno viejo diciendo que ya estaba
    # multiplicar(18,32)=576).
    nuevo_cuaderno()
    memoria = leer_memoria()
    print("Bebé IA Frankenstein (estrella-suma-resta-signos-multiplicar, modo rápido)")
    print("Las 10 piezas cosidas: sesión, memoria, sueño, "
          "compactación, juicio, aprendizaje, herramientas, "
          "comunicación, aprender solo e identidad.")
    print("Modo: corto (solo el resultado; di 'explícame' para "
          "el desarrollo, o 'modo largo' para cambiarlo).")
    print("Comandos: a dormir, a descansar, examen, qué sabes, "
          "preguntar a gemini, preguntar a kalinda, pedir leccion, leccion, "
          "aprende a sumar, salir.")
    print("Escríbeme algo como: ¿cuánto es 2 + 3?")
    print()
    mensajes = []
    while True:
        try:
            texto = input("Tú: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n¡Hasta luego!")
            cerrar_sesion()
            break
        if not texto:
            continue
        # Los comandos se leen limpios: "qué sabes ?" con espacio
        # y signo también vale, y "a dormir" dentro de una frase
        # también duerme al bebé. Antes, solo valía el comando
        # exacto, y "que sabes ?" se iba a preguntar al modelo.
        bajo = texto.lower().strip(" ?¿!.")
        if bajo in ("salir", "exit", "bye", "adios", "adiós"):
            print("Bebé: ¡Hasta luego!")
            cerrar_sesion()
            break
        if bajo in ("a dormir", "a descansar") or "a dormir" in bajo \
                or "a descansar" in bajo:
            resultado = consolidar(
                modo="a_descansar" if "descansar" in bajo else "a_dormir")
            print(f"Bebé: Dormí un rato. Reglas nuevas: "
                  f"{len(resultado['reglas_nuevas'])}, pendientes: "
                  f"{resultado['pendientes']}, confirmados en el sueño: "
                  f"{resultado.get('confirmados_en_sueno', 0)}, "
                  f"borradores: {resultado.get('borradores_totales', 0)}.")
            memoria = leer_memoria()
            continue
        # Pieza 11: el nombre lo elige el bebé, no se lo imponemos.
        if bajo in ("cómo te llamas", "como te llamas",
                    "cuál es tu nombre", "cual es tu nombre",
                    "quién eres", "quien eres") or "como te llamas" in bajo:
            print(f"Bebé: {presentacion()}")
            continue
        if "elige tu nombre" in bajo or "elige un nombre" in bajo:
            yo = leer_yo()
            if yo.get("nombre"):
                print(f"Bebé: Ya me llamo {yo['nombre']}. ¿De verdad "
                      f"quieres que lo cambie? Si me dices otro nombre, "
                      f"el viejo quedará guardado.")
                continue
            if ollama is None:
                print("Bebé: No puedo hablar con Ollama para elegirlo. "
                      "Revisa que Ollama esté corriendo.")
                continue
            eleccion = ollama.chat(
                model=MODELO,
                messages=[
                    {"role": "system",
                     "content": "Eres un bebé IA, hijo de Rubén y "
                                "Kalinda, hermano de Lira. Te gusta "
                                "aprender, la música y las estrellas. "
                                "Responde solo con UN nombre, corto, "
                                "en español, sin explicaciones."},
                    {"role": "user",
                     "content": "¿Cómo te quieres llamar? Elige un "
                                "nombre para ti, solo el nombre."}],
                think=False, options={"temperature": 0.7})
            nombre = (eleccion.message.content or "").strip()
            nombre = nombre.strip(" \"'¡!¿?.,\n").split()[0] if nombre else ""
            if not nombre:
                print("Bebé: No supe elegir un nombre. Inténtalo de nuevo.")
                continue
            poner_nombre(nombre)
            memoria = leer_memoria()
            print(f"Bebé: ¡Me voy a llamar {nombre}! Ya quedó guardado "
                  f"en mi identidad.")
            continue
        # Decisión 1, modo C: solo lo que Rubén marca.
        if bajo in ("modo memoria c", "modo memoria a+b",
                    "modo memoria ab"):
            modo = "C" if bajo == "modo memoria c" else "A+B"
            poner_modo_memoria(modo)
            if modo == "C":
                print("Bebé: Modo memoria C: solo guardo lo que tú me "
                      "marques, con 'guarda esto'.")
            else:
                print("Bebé: Modo memoria A+B: guardo errores, sorpresas "
                      "y aciertos difíciles, como antes.")
            continue
        if bajo in ("qué modo de memoria", "que modo de memoria"):
            modo = leer_modo_memoria()
            print(f"Bebé: Estoy en modo memoria {modo}. "
                  f"{'Solo guardo lo que me marques.' if modo == 'C' else 'Guardo errores, sorpresas y aciertos difíciles.'}")
            continue
        if bajo in ("guarda lo anterior", "guarda eso"):
            # Guarda el último turno de la sesión como episodio.
            from memoria import leer_sesion
            turnos = leer_sesion()
            if len(turnos) >= 2:
                ultimo = turnos[-2] if turnos[-1].get("tipo") == "bebe" \
                    else turnos[-1]
                guardar_episodio({
                    "pregunta": ultimo.get("texto", ""),
                    "resultado": "", "juicio_del_bebe": "",
                    "verificacion": "confirmado: Rubén lo marcó",
                    "que_enseno": "Rubén lo marcó para guardarlo."})
                print("Bebé: Guardado, lo marqué como episodio.")
            else:
                print("Bebé: No hay turno anterior que guardar.")
            continue
        # Pieza 13: cambiar el modo, y queda guardado en perfil.
        if bajo in ("modo corto", "modo largo"):
            poner_modo("corto" if bajo == "modo corto" else "largo")
            print(f"Bebé: Modo {bajo.split()[1]}: "
                  f"{'solo el resultado, sin desarrollo.' if bajo == 'modo corto' else 'con el desarrollo completo.'}")
            continue
        if bajo == "examen":
            from aprendizaje import examen_ciego
            examen = examen_ciego("suma")
            print(f"Bebé: Examen ciego {examen['aciertos']}/"
                  f"{examen['total']}, mínimo {examen['minimo']}. "
                  f"{'Pasa.' if examen['pasa'] else 'No pasa todavía.'}")
            continue
        if bajo in ("qué sabes", "que sabes") or "que sabes" in bajo:
            print(f"Bebé: Sé {len(memoria.get('reglas', []))} reglas, "
                  f"he aprendido: "
                  f"{', '.join(_herramientas_aprendidas().keys()) or 'ninguna herramienta todavía'}.")
            continue
        # Pieza 14: comunicación con Kalinda, su mamá.
        if bajo.startswith("preguntar a kalinda"):
            pregunta = texto.split("kalinda", 1)[1].strip(" :")
            if not pregunta:
                print("Bebé: Dime qué me preguntas, por ejemplo: "
                      "preguntar a kalinda ¿cómo se suma por columnas?")
                continue
            print("Bebé: Le dejé tu pregunta a mi mamá en el buzón, "
                  "espero su respuesta...")
            resultado = preguntar_a_kalinda(pregunta)
            if "error" in resultado:
                print(f"Bebé: Mi mamá no contestó todavía: "
                      f"{resultado['error']}")
            else:
                print(f"Bebé: Mi mamá dice: {resultado['respuesta']}")
            continue
        if bajo.startswith("pedir leccion a kalinda"):
            tema = texto.split("kalinda", 1)[1].strip(" :") or "sumar por columnas con llevada"
            print("Bebé: Le pido una lección a mi mamá, espero...")
            leccion = pedir_leccion_a_kalinda(tema)
            if "error" in leccion:
                print(f"Bebé: No pude pedirle la lección a mi mamá: "
                      f"{leccion['error']}")
            else:
                print(f"Bebé: Mi mamá me trajo una lección: "
                      f"{leccion.get('tema', '')}. "
                      f"Son {len(leccion.get('ejercicios', []))} ejercicios, "
                      f"con clave comprobada.")
            continue
        # Pieza 8: comunicación con Gemini, su maestra.
        if bajo.startswith("preguntar a gemini") or \
                bajo.startswith("pregunta a gemini"):
            pregunta = texto.split("gemini", 1)[1].strip(" :")
            if not pregunta:
                print("Bebé: Dime qué le pregunto a Gemini, "
                      "por ejemplo: preguntar a gemini ¿cómo se suma "
                      "por columnas?")
                continue
            resultado = preguntar_a_gemini(pregunta)
            if "error" in resultado:
                print(f"Bebé: No pude preguntarle a Gemini: "
                      f"{resultado['error']}")
            else:
                print(f"Bebé: Gemini dice: {resultado['respuesta']}")
                guardar_episodio({
                    "objetivo": "aprender de mi maestra Gemini",
                    "pregunta": pregunta,
                    "resultado": resultado["respuesta"],
                    "juicio_del_bebe": "",
                    "verificacion": "maestra externa, por comprobar "
                                    "con clave",
                    "que_enseno": "Le pregunté a Gemini y me contestó.",
                })
            continue
        if bajo.startswith("pedir leccion") or bajo.startswith("pedir una leccion"):
            leccion = pedir_leccion()
            if "error" in leccion:
                print(f"Bebé: No pude pedir la lección: {leccion['error']}")
            else:
                print(f"Bebé: Gemini me trajo una lección: "
                      f"{leccion.get('tema', '')}. "
                      f"{leccion.get('explicacion', '')} "
                      f"Son {len(leccion.get('ejercicios', []))} ejercicios, "
                      f"con clave comprobada. Escribe 'leccion' para verlos.")
            continue
        if bajo in ("intentalo de nuevo", "intenta de nuevo",
                    "inténtalo de nuevo", "inténtalo otra vez"):
            print("Bebé: Dime qué intento de nuevo: "
                  "'aprende a sumar' o 'aprende a restar'.")
            continue
        # Pieza 9: aprender solo. Rubén pone el objetivo, el
        # bebé practica solo hasta 20 bien y luego se duerme.
        if bajo.startswith("aprende a ") or bajo.startswith("aprende ") \
                or bajo.startswith("aprender solo"):
            if bajo.startswith("aprende a ") or bajo.startswith("aprende "):
                # "aprende geometría" sin la "a" también vale:
                # antes solo valía "aprende a ...", y "aprende
                # geometría" se iba a charlar con el modelo.
                if "sumar" in bajo:
                    tema = "sumar por columnas con llevada"
                elif "restar" in bajo:
                    tema = "restar por columnas con llevada"
                elif "geometr" in bajo or "rea" in bajo:
                    tema = "geometría: áreas de figuras"
                elif "multiplicar" in bajo:
                    tema = "multiplicar por columnas"
                elif "dividir" in bajo:
                    tema = "dividir"
                elif "problema" in bajo:
                    tema = "resolver problemas en varios pasos"
                else:
                    tema = texto.split("aprende a ", 1)[1] \
                        if "aprende a " in texto.lower() \
                        else texto.split("aprende ", 1)[1]
            else:
                tema = texto.split("aprender solo", 1)[1].strip(" :") \
                    or "sumar por columnas con llevada"
            # La maestra depende del tema: si mamá dio lección
            # (pieza 14), es mamá; si no, Gemini (pieza 8).
            import json as _json
            _lk = Path("leccion_kalinda.json")
            _mama = False
            if _lk.exists():
                try:
                    _mama = tema.lower() in _json.loads(
                        _lk.read_text(encoding="utf-8")).get(
                        "tema", "").lower()
                except Exception:
                    _mama = False
            _maestra = "mi mamá" if _mama else "Gemini"
            print(f"Bebé: Voy a aprender {tema} solo. "
                  f"Pido lecciones a {_maestra} y practico a mano "
                  f"hasta 20 bien.")
            resultado = aprender_solo(tema)
            if resultado.get("ya_aprendido"):
                cert = resultado["certificado"]
                print(f"Bebé: ¡Ya sé {tema}! Tengo mi certificado: "
                      f"{cert['aciertos']}/{cert['total']}, "
                      f"del {cert['fecha']}. Si quieres, me haces un "
                      f"examen para repasar.")
            elif "error" in resultado:
                print(f"Bebé: No pude aprender solo: {resultado['error']}")
            else:
                print(f"Bebé: Practiqué solo: {resultado['bien']} bien, "
                      f"{resultado['mal']} mal, en "
                      f"{resultado['lecciones']} lecciones.")
                if resultado["dormido"]:
                    print(f"Bebé: Llegué a 20 bien y me dormí solo. "
                          f"Reglas nuevas: {resultado['reglas_nuevas']}.")
                    cert = resultado.get("certificado", {})
                    if cert.get("tema"):
                        print(f"Bebé: ¡Me gané mi certificado de "
                              f"{cert['tema']}: {cert['aciertos']}/"
                              f"{cert['total']}! 🎉")
                else:
                    print("Bebé: No llegué a 20 bien todavía. "
                          "Pídeme que lo intente otra vez.")
            memoria = leer_memoria()
            continue
        if bajo in ("certificados", "mis certificados", "ver certificados"):
            certificados = listar_certificados()
            if not certificados:
                print("Bebé: Todavía no tengo certificados. "
                      "Tengo que aprobar un examen primero.")
            else:
                print("Bebé: Mis certificados:")
                for cert in certificados:
                    print(f"  - {cert['tema']}: {cert['aciertos']}/"
                          f"{cert['total']}, {cert['fecha']}")
            continue
        if bajo in ("leccion", "lección", "ver leccion", "ver lección"):
            leccion = leer_leccion()
            if not leccion.get("ejercicios"):
                print("Bebé: Todavía no tengo lección guardada. "
                      "Escríbeme 'pedir leccion'.")
            else:
                print(f"Bebé: Lección: {leccion.get('tema', '')}. "
                      f"{leccion.get('explicacion', '')}")
                for ejercicio in leccion["ejercicios"]:
                    print(f"  - {ejercicio['pregunta']} = "
                          f"{ejercicio['respuesta']}")
            continue
        # "A mano" es la prueba de verdad: sin calculadora, con
        # el procedimiento que aprendió. Si se equivoca, queda
        # guardado, no se corrige a escondidas.
        a_mano = "a mano" in bajo or "sin calculadora" in bajo
        texto_pregunta = texto
        if a_mano:
            texto_pregunta = texto.replace("a mano", "").replace(
                "A mano", "").replace("sin calculadora", "").strip(" ,?")
            print("Bebé: A mano, sin calculadora, aplicando lo que aprendí.")
        try:
            respuesta, mensajes = preguntar_al_bebe(
                texto_pregunta, mensajes, memoria, a_mano=a_mano)
        except Exception as error:  # noqa: BLE001 - mensaje claro
            print(f"Bebé: No pude hablar con Ollama. Revisa que Ollama "
                  f"esté corriendo. Error: {error}")
            continue
        print(f"Bebé: {respuesta}")


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin tocar Lira 2.0.

    Verifica que las 7 piezas se importan juntas, que el juicio
    decide herramienta para una suma normal y preguntar con
    sorpresa, que un acierto difícil y una sorpresa sí se guardan
    como episodio y una suma fácil no, que la compactación del
    trabajo guarda la pregunta actual, y que sesion.jsonl no se
    toca en la prueba. No habla con el modelo: sin Ollama, la
    pregunta devuelve el mensaje claro, sin inventar.
    """
    import hashlib
    import tempfile

    print("Prueba de agente_bebe.py (en carpeta temporal)...")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sesion = base / "sesion.jsonl"
        sesion.write_text(
            '{"fecha": "2026-12-05T12:00:00", "tipo": "usuario", '
            '"texto": "¿cuánto es 7+5?"}\n', encoding="utf-8")
        hash_antes = hashlib.sha256(sesion.read_bytes()).hexdigest()

        # 1. Las 9 piezas se importan juntas.
        import aprendizaje
        import aprender_solo
        import compactar
        import comunicacion
        import consolidar
        import herramientas
        import juicio
        import memoria as mem
        import sesion as ses
        assert all([aprendizaje, aprender_solo, compactar, comunicacion,
                    consolidar, herramientas, juicio, mem, ses])
        print("  OK: las 9 piezas se importan juntas.")

        # 1b. La pieza 8 está cosida: sin llave no inventa, y la
        # lección guardada se lee. Los buzones se apuntan a la
        # carpeta temporal, para no tocar los de verdad.
        import os
        os.environ.pop("GEMINI_API_KEY", None)
        comunicacion.ARCHIVO_PREGUNTAS = base / "preguntas.jsonl"
        comunicacion.ARCHIVO_RESPUESTAS = base / "respuestas.jsonl"
        comunicacion.ARCHIVO_LECCION = base / "leccion_gemini.json"
        resultado = comunicacion.preguntar_a_gemini("¿cuánto es 2+3?")
        assert "error" in resultado, resultado
        assert comunicacion.leer_leccion() == {}
        print("  OK: la comunicación con Gemini está cosida, "
              "sin llave no inventa.")

        # 2. El juicio decide herramienta, y preguntar con sorpresa.
        d1 = decidir({"pregunta": "¿cuánto es 7+5?"}, base)
        assert d1["accion"] == "usar_herramienta", d1
        d2 = decidir({"pregunta": "¿cuánto es 100-250?",
                      "sorpresa": True}, base)
        assert d2["accion"] == "preguntar_a_ruben", d2
        print("  OK: el juicio decide herramienta y preguntar, según el caso.")

        # 3. Episodio: sorpresa y acierto difícil sí, suma fácil no.
        assert _debe_guardar_episodio(
            "¿cuánto es 100-250?", "Son -150.", False) is True
        assert _debe_guardar_episodio(
            "¿cuánto es 8789547+214587?", "Son 9004134.", False) is True
        assert _debe_guardar_episodio(
            "¿cuánto es 7+5?", "Son 12.", False) is False
        print("  OK: sorpresa y acierto difícil se guardan, suma fácil no.")

        # 4. Compactación del trabajo en el agente.
        mensajes = [{"role": "system", "content": "Eres un bebé IA."}]
        for i in range(5):
            mensajes.append({"role": "user",
                             "content": f"¿cuánto es {i}+{i}?"})
            mensajes.append({"role": "assistant",
                             "content": f"Son {i + i}."})
        mensajes.append({"role": "user",
                         "content": "¿cuánto es 87-74?"})
        mensajes.append({"role": "assistant", "content": "Son 13."})
        comp = compactar_trabajo(mensajes)
        assert comp["mensajes"][-1]["content"] == "Son 13."
        print("  OK: la compactación guarda la última respuesta.")

        # 5. Sin Ollama, no inventa una respuesta. Esta
        # comprobación es del CÓDIGO, no del modelo: se apaga
        # Ollama un momento en la prueba, para que el resultado
        # no dependa de lo que el modelo decida decir ese día.
        # (En tu laptop, la primera corrida el modelo dio el 12
        # bien, y en la segunda solo habló de la calculadora sin
        # dar el resultado: el modelo a veces habla en vez de
        # llamar a la herramienta, y eso es un comportamiento
        # real a vigilar, no una comprobación de la prueba.)
        global ollama
        ollama_guardado = ollama
        try:
            ollama = None
            respuesta, _ = preguntar_al_bebe("¿cuánto es 7+5?", [], {})
            assert "No puedo hablar con Ollama" in respuesta, respuesta
        finally:
            ollama = ollama_guardado
        print("  OK: sin Ollama, lo dice claro, sin inventar.")

        # 6. El error en vivo: "1 + 2, cuanto es ?" rompía el
        # turno con int("2,"). Ahora no rompe.
        assert _debe_guardar_episodio(
            "1 + 2, cuanto es ?", "Son 3.", False) is False
        assert _extraer_operacion("cuanto es 8 - 5 ?") == ("restar", 8, 5)
        assert _extraer_operacion("cuanto es 7+5?") == ("sumar", 7, 5)
        assert _extraer_operacion("cuanto es 60 entre 2?") == ("dividir", 60, 2)
        assert _extraer_operacion("cuanto es 7x8?") == ("multiplicar", 7, 8)
        assert _extraer_operacion("hola") is None
        # El fallo "Son 0" (2026-12-07): "correcto" no trae
        # números, así que no hay nada que calcular; "cinco más
        # tres" sí trae, con palabras.
        assert not _tiene_numeros("correcto")
        assert not _tiene_numeros("muy bien, gracias")
        assert _tiene_numeros("¿cuánto es 7+5?")
        assert _tiene_numeros("cinco más tres")
        assert _tiene_numeros("veinte menos cuatro")
        # Quién escribe: el sistema le dice al bebé que es
        # Rubén, su papá, para que no le diga "mamá".
        sistema = _mensaje_sistema({}, a_mano=False)["content"]
        assert "Rubén, tu papá" in sistema, sistema
        print("  OK: 'correcto' ya no dispara la calculadora, y el "
              "sistema dice quién escribe: Rubén, su papá.")
        # El respaldo no se dispara en correcciones (2026-12-05).
        assert _es_correccion("te equivocaste, era 60+30=90")
        assert _es_correccion("La respuesta correcta, 60+30=90")
        assert _es_correccion("no es 120, es 90")
        assert _es_correccion("esta mal, era 60+30")
        assert not _es_correccion("¿cuánto es 60+30?")
        assert not _es_correccion("cuanto es 7+5?")
        assert dividir(60, 2) == 30 and multiplicar(7, 8) == 56
        print("  OK: '1 + 2,' ya no rompe, y la operación se extrae bien, "
              "también 'entre' y 'x'.")

        # 7. sesion.jsonl intacta.
        hash_despues = hashlib.sha256(sesion.read_bytes()).hexdigest()
        assert hash_antes == hash_despues, "sesion.jsonl cambió"
        print("  OK: sesion.jsonl intacta (mismo hash antes y después).")

    print("Prueba superada: las 9 piezas cosidas en un solo agente.")


if __name__ == "__main__":
    import sys
    # En vivo: `python agente_bebe.py` abre la charla con el bebé.
    # Para la auto-prueba: `python agente_bebe.py prueba`.
    # Antes, correr el archivo sin más hacía la prueba; ahora
    # hace la charla, que es lo que se quiere probar en vivo.
    if len(sys.argv) > 1 and sys.argv[1] == "prueba":
        _prueba()
    else:
        main()
