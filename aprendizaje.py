# Aprendizaje / LoRA del bebé IA — Pieza 6 del Frankenstein
# Diseño en niveles-de-memoria-diseno.md, secciones 2, 3 y 5,
# y en memoria-y-pesos.md: los pesos solo cambian en una sesión
# de entrenamiento, nunca platicando.
# Módulo: aprendizaje.py. Vive junto a sesion.py, memoria.py,
# consolidar.py, compactar.py y juicio.py, en la carpeta Lira 2.0.
#
# QUÉ ES, EN UNA FRASE:
#   El entrenador de dentro: el bebé genera sus propios
#   ejercicios, prepara sus datos, se examina a ciegas, y
#   solo guarda el cambio si el examen mejora o queda igual.
#
# HONESTIDAD PRIMERO — QUÉ HACE Y QUÉ NO HACE ESTE ARCHIVO:
#   - SÍ hace: genera ejercicios nuevos con clave, prepara el
#     archivo de datos para entrenar, revisa qué falta para
#     entrenar de verdad, guarda la copia del LoRA anterior
#     para revertir, y corre el examen ciego del procedimiento.
#   - NO hace: no entrena los pesos de qwen de verdad, ni
#     finge que lo hizo. Entrenar un LoRA de 4B necesita
#     torch + peft (o Unsloth) y una GPU con memoria
#     suficiente, y eso no está en este espacio ni se
#     instala solo. Si falta algo, entrenar() lo dice claro
#     y no crea ningún peso falso.
#   - El examen que corre aquí comprueba el PROCEDIMIENTO
#     (la regla en pasos, con la aritmética de Python como
#     clave), no los pesos del modelo. El examen ciego con
#     el modelo de verdad es un paso aparte, después del
#     entrenamiento real, y se corre con el mismo examen
#     de 50 ejercicios nuevos, mínimo 45 bien (decisión 2).
#
# LA RUTA DE ENTRENAMIENTO, TODAVÍA SIN DECIDIR:
#   Hay dos rutas, y Rubén decide cuál, no este archivo:
#   A. En su laptop, con WSL2 / Ubuntu, con Unsloth o peft.
#      Es lo más local, pero con 6 GB de VRAM va justo:
#      lote chico, contexto corto.
#   B. En Colab gratis, y luego exportar el LoRA a Ollama
#      para correrlo en local. Es la ruta más fácil para
#      entrenar, y el bebé sigue siendo local después.
#   En las dos rutas, el archivo de datos que prepara este
#   módulo es el mismo, y el examen y la reversión son los
#   mismos. Por eso esta pieza se puede construir ahora,
#   sin decidir la ruta todavía.
#
# ORDEN, COMO YA DECIDISTE:
#   Primero aprender a sumar por dentro, con el procedimiento,
#   y solo cuando lo domine (20 veces bien + examen de 50 con
#   al menos 45 bien), enseñarle a usar la calculadora y
#   guardar ese uso en su memoria. La calculadora ya existe,
#   pero enseñar su uso va después, no antes.
#
# ARCHIVOS QUE TOCA: datos_entrenamiento_<tema>.jsonl (los
# datos, con su clave), lora_config.json (la configuración
# del LoRA), lora_antes/ (la copia anterior, para revertir).
# ARCHIVO QUE NUNCA TOCA: sesion.jsonl. El diario completo
# queda intacto, siempre.

import importlib.util
import json
import random
import re
from pathlib import Path

CARPETA = Path(__file__).parent
CARPETA_LORA_ANTES = CARPETA / "lora_antes"

# Decisión 2 de Rubén: automatizar solo con 50 ejercicios
# nuevos y al menos 45 bien. El examen de promoción de una
# regla (20, mínimo 18) es otra cosa, y vive en consolidar.py.
EXAMEN_N = 50
EXAMEN_MINIMO = 45
# Semillas distintas, a propósito: el entrenamiento usa 7 y el
# examen 12345. Antes los dos usaban 7 y el examen repetía los
# números del entrenamiento: no era ciego de verdad.
SEMILLA_ENTRENAMIENTO = 7
SEMILLA_EXAMEN = 12345

# Configuración del LoRA, chica a propósito: r=8, alpha=16.
# Un LoRA chico cambia poco los pesos, y eso es lo que se
# quiere para un bebé que aprende una cosa a la vez. No es
# una configuración medida, es un punto de partida para
# probar en la ruta que Rubén elija, y se anota como tal.
LORA_CONFIG = {
    "r": 8,
    "alpha": 16,
    "dropout": 0.05,
    "target_modules": ["q_proj", "v_proj"],
    "task": "CAUSAL_LM",
    "nota": ("Punto de partida, no medido. Si el entrenamiento "
             "empeora el examen, se revierte y se revisa."),
}


def pasos_dividir_con_resto(a: int, b: int) -> list:
    """División larga de dos cifras entre una, con estado visible.

    Se divide primero la columna de las decenas y luego el número
    que se forma al bajar las unidades. Cada paso deja escrito el
    dígito del cociente, el producto, la resta y el resto parcial.
    El cierre separa cociente y resto sin ambigüedad.
    """
    if not (10 <= a <= 99 and 2 <= b <= 9):
        raise ValueError("dividir_con_resto usa dividendo 10..99 y divisor 2..9")
    cociente, resto = divmod(a, b)
    decenas, unidades = divmod(a, 10)
    digito_decenas = decenas // b
    producto_decenas = digito_decenas * b
    resto_parcial = decenas - producto_decenas
    junto = resto_parcial * 10 + unidades
    digito_unidades = junto // b
    producto_unidades = digito_unidades * b
    return [
        (f"Divido las decenas: {decenas} entre {b} cabe "
         f"{digito_decenas}, escribo {digito_decenas}."),
        f"Multiplico {digito_decenas}x{b}={producto_decenas}.",
        (f"Resto {decenas}-{producto_decenas}={resto_parcial}, "
         f"resto parcial {resto_parcial}."),
        f"Bajo el {unidades}: junto {junto}.",
        (f"Divido {junto} entre {b}: cabe {digito_unidades}, "
         f"escribo {digito_unidades}."),
        f"Multiplico {digito_unidades}x{b}={producto_unidades}.",
        f"Resto {junto}-{producto_unidades}={resto}, resto {resto}.",
        f"Cociente: {cociente}.",
    ]


def extraer_cociente_resto(texto: str):
    """Extrae (cociente, resto) del cierre explícito, o None.

    Solo acepta la forma «cociente N, resto R» (con o sin dos puntos
    tras cada etiqueta). No adivina desde los dos últimos números:
    en división, confundir cociente y resto sería calificar mal.
    """
    coincidencias = re.findall(
        r"cociente\s*:?\s*(\d+)\s*,\s*resto\s*:?\s*(\d+)",
        str(texto), flags=re.IGNORECASE)
    if not coincidencias:
        return None
    cociente, resto = coincidencias[-1]
    return int(cociente), int(resto)


def _numeros_vistos(carpeta: Path) -> set:
    """Números que el bebé ya vio en sus episodios: el examen
    y los datos de entrenamiento nunca los repiten."""
    vistos = set()
    archivo = carpeta / "episodios.jsonl"
    if not archivo.exists():
        return vistos
    with archivo.open(encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea:
                continue
            ep = json.loads(linea)
            for clave in ("pregunta", "resultado"):
                for token in str(ep.get(clave, "")).replace(
                        "-", " ").replace("+", " ").split():
                    token = token.strip(".,;:()")
                    if token.isdigit():
                        vistos.add(int(token))
    return vistos


def generar_ejercicios(tema: str, n: int = EXAMEN_N,
                       numeros_vistos: set = None,
                       semilla: int = 7) -> list:
    """Genera n ejercicios nuevos que el bebé nunca vio, con
    su clave. Cada ejercicio es (a, b, esperado). La clave es
    la aritmética de Python, no el modelo. Sin clave, el
    examen no confirma nada."""
    rnd = random.Random(semilla)
    vistos = numeros_vistos or set()
    ejercicios = []
    intentos = 0
    pares_entrenados = (_pares_entrenados(tema)
                        if tema in ("multiplicar", "dividir_con_resto")
                        else set())
    while len(ejercicios) < n and intentos < n * 50:
        intentos += 1
        if tema == "dividir_con_resto":
            # División larga: dividendo de 2 cifras, divisor de
            # una, sin división exacta. La clave es la pareja
            # (cociente, resto), no un solo número.
            a = rnd.randint(10, 99)
            b = rnd.randint(2, 9)
            cociente, resto = divmod(a, b)
            if resto == 0:
                continue
            esperado = (cociente, resto)
        elif tema == "multiplicar":
            # Multiplicar por columnas: a y b de 2 cifras,
            # clave = a*b. Igual que los datos de
            # generar_datos_multiplicar.py (semilla 7).
            a = rnd.randint(10, 99)
            b = rnd.randint(10, 99)
            esperado = a * b
        elif tema == "signos":
            # Ley de los signos: a y b con signo, clave = a+b.
            # 4 formas en rotación: -A-B, -A+B, A-B (negativo),
            # A+B. La pregunta se arma con el operador que sale
            # del signo de b (ver _texto_ejercicio).
            forma = ["neg_menos", "neg_mas", "pos_menos_neg",
                     "pos_mas"][len(ejercicios) % 4]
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
            esperado = a + b
            if forma == "pos_menos_neg" and esperado >= 0:
                continue
            if forma == "neg_mas" and esperado == 0:
                continue
        elif tema == "resta_negativo":
            a = rnd.randint(1, 999)
            b = rnd.randint(a + 1, 9999)
            esperado = a - b
        elif tema in ("resta_normal", "resta"):
            b = rnd.randint(1, 999)
            a = rnd.randint(b + 1, 9999)
            esperado = a - b
        else:  # suma, por defecto
            a = rnd.randint(1, 999)
            b = rnd.randint(1, 999)
            esperado = a + b
        if tema in ("multiplicar", "dividir_con_resto"):
            # La ceguera es por pareja: los divisores 2..9 y casi
            # todos los dividendos ya aparecieron en otros temas.
            if (a, b) in pares_entrenados:
                continue
            if (a, b) in {(x, y) for x, y, _ in ejercicios}:
                continue
        elif a in vistos or b in vistos:
            continue
        ejercicios.append((a, b, esperado))
    return ejercicios


def generar_datos_entrenamiento(tema: str, n: int = 100,
                                carpeta: Path = None,
                                semilla: int = 7) -> dict:
    """Prepara el archivo de datos para entrenar el LoRA.

    Cada dato es una pregunta, el procedimiento en pasos y
    la respuesta, con números que el bebé nunca vio. El
    procedimiento viene de procedimientos.json si está, y
    si no, de una plantilla corta. Los datos se guardan en
    datos_entrenamiento_<tema>.jsonl, y no se entrena nada
    aquí: preparar los datos no es entrenar.
    """
    base = Path(carpeta) if carpeta else CARPETA
    vistos = _numeros_vistos(base)
    ejercicios = generar_ejercicios(tema, n=n, numeros_vistos=vistos,
                                    semilla=semilla)
    procedimientos = {}
    archivo_proc = base / "procedimientos.json"
    if archivo_proc.exists():
        procedimientos = json.loads(archivo_proc.read_text(
            encoding="utf-8"))
    pasos = procedimientos.get(tema, {}).get("pasos") or [
        "Suma o resta por columnas, con llevada o prestada.",
        "El resultado es la suma o la resta.",
    ]
    operador = ("/" if tema == "dividir_con_resto" else
                "x" if "multiplicar" in tema else
                "-" if "resta" in tema else "+")
    datos = []
    for a, b, esperado in ejercicios:
        if tema == "dividir_con_resto":
            instruccion = ("Eres un bebé IA que está aprendiendo "
                           "a dividir con resto. No adivines.")
            pregunta = f"¿cuánto es {a}/{b} con resto?"
            procedimiento = pasos_dividir_con_resto(a, b)
            respuesta = f"cociente {esperado[0]}, resto {esperado[1]}"
        else:
            instruccion = ("Eres un bebé IA que está aprendiendo "
                           "a sumar y restar. No adivines.")
            pregunta = f"¿cuánto es {a}{operador}{b}?"
            procedimiento = pasos
            respuesta = str(esperado)
        datos.append({
            "instruccion": instruccion,
            "pregunta": pregunta,
            "procedimiento": procedimiento,
            "respuesta": respuesta,
        })
    archivo = base / f"datos_entrenamiento_{tema}.jsonl"
    with archivo.open("w", encoding="utf-8") as f:
        for dato in datos:
            f.write(json.dumps(dato, ensure_ascii=False) + "\n")
    return {"tema": tema, "datos": len(datos),
            "archivo": str(archivo), "semilla": semilla,
            "nota": "Datos preparados. Entrenar es un paso aparte."}


def verificar_requisitos() -> dict:
    """Revisa qué falta para entrenar de verdad, sin instalar
    nada. Devuelve qué hay y qué falta: torch, peft,
    transformers, y si hay GPU. Si falta algo, entrenar()
    no corre, y lo dice claro."""
    paquetes = ["torch", "peft", "transformers", "trl", "unsloth"]
    hay = {}
    for nombre in paquetes:
        hay[nombre] = importlib.util.find_spec(nombre) is not None
    gpu = False
    try:
        import torch  # noqa: F401
        gpu = torch.cuda.is_available()
    except Exception:  # noqa: BLE001 - si no hay torch, no hay GPU aquí
        gpu = False
    falta = [nombre for nombre, presente in hay.items()
             if not presente]
    return {"hay": hay, "gpu_disponible": gpu, "falta": falta,
            "listo_para_entrenar": not falta and gpu,
            "nota": ("Si falta algo, no se entrena. Instalar es "
                     "una decisión de Rubén, no de este archivo.")}


def preparar_entrenamiento(tema: str = "suma",
                           carpeta: Path = None) -> dict:
    """Deja todo listo para entrenar, sin entrenar.

    Guarda la copia del LoRA anterior en lora_antes/ (si no
    hay LoRA anterior, deja el marcador PENDIENTE.txt, como
    en consolidar.py), guarda lora_config.json, y prepara
    los datos. Devuelve el plan y lo que falta, para que
    Rubén elija la ruta: WSL2 en su laptop, o Colab gratis.
    """
    base = Path(carpeta) if carpeta else CARPETA
    lora_antes = base / "lora_antes"
    lora_antes.mkdir(exist_ok=True)
    marcador = lora_antes / "PENDIENTE.txt"
    if not marcador.exists():
        marcador.write_text(
            "Copia del LoRA anterior, para revertir si el "
            "entrenamiento empeora el examen.\nTodavía no hay "
            "entrenamiento: esto es solo el marcador.\n",
            encoding="utf-8")
    config_archivo = base / "lora_config.json"
    with config_archivo.open("w", encoding="utf-8") as f:
        json.dump(LORA_CONFIG, f, ensure_ascii=False, indent=2)
        f.write("\n")
    datos = generar_datos_entrenamiento(tema, carpeta=base,
                                      semilla=SEMILLA_ENTRENAMIENTO)
    requisitos = verificar_requisitos()
    return {"tema": tema, "datos": datos,
            "config": str(config_archivo),
            "copia_anterior_en": str(lora_antes),
            "requisitos": requisitos,
            "ruta_pendiente": ("WSL2 en tu laptop, o Colab gratis "
                               "y luego exportar a Ollama. "
                               "Tú decides cuál."),
            "nota": "Todo listo para entrenar. No se entrenó nada."}


def _numeros_entrenados(tema: str, base: Path) -> set:
    """Números del archivo de entrenamiento, para que el examen
    nunca los repita. Un examen ciego no pregunta lo entrenado."""
    archivo = base / f"datos_entrenamiento_{tema}.jsonl"
    numeros = set()
    if not archivo.exists():
        return numeros
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        try:
            dato = json.loads(linea)
        except Exception:
            continue
        for token in str(dato.get("pregunta", "")).replace(
                "-", " ").replace("+", " ").replace("/", " ").split():
            if token.strip(".,;:()").isdigit():
                numeros.add(int(token.strip(".,;:()")))
    return numeros


def _pares_entrenados(tema: str, base: Path = None) -> set:
    """Parejas (a, b) del archivo de entrenamiento, para que
    el examen nunca repita el ejercicio entrenado. Para
    multiplicar la ceguera es por pareja, no por número."""
    base = Path(base) if base else CARPETA
    archivo = base / f"datos_entrenamiento_{tema}.jsonl"
    pares = set()
    if not archivo.exists():
        return pares
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        try:
            dato = json.loads(linea)
        except Exception:
            continue
        m = re.search(r"(\d+)(?:x|/)(\d+)",
                      str(dato.get("pregunta", "")))
        if m:
            pares.add((int(m.group(1)), int(m.group(2))))
    return pares


def examen_ciego(tema: str, carpeta: Path = None,
                 responder=None) -> dict:
    """Examen ciego del MODELO, con 50 ejercicios nuevos y
    mínimo 45 bien (decisión 2).

    Antes era tautológico: calculaba a+b en Python y lo comparaba
    con la clave, que también era a+b en Python. Siempre 50/50.
    Ahora cada ejercicio se le pregunta al modelo (Ollama,
    think=False, temperature 0, solo el número) y se califica con
    la clave de Python. Sin Ollama, lo dice claro y no inventa.
    Los ejercicios usan la semilla 12345, distinta de la del
    entrenamiento (7), y excluyen los números entrenados: el
    examen nunca repite lo entrenado.
    """
    base = Path(carpeta) if carpeta else CARPETA
    if tema == "dividir_con_resto":
        # No se excluyen números sueltos (el divisor solo puede ser
        # 2..9); generar_ejercicios excluye las parejas entrenadas.
        vistos = set()
    else:
        vistos = _numeros_vistos(base) | _numeros_entrenados(tema, base)
    ejercicios = generar_ejercicios(tema, n=EXAMEN_N,
                                    numeros_vistos=vistos,
                                    semilla=SEMILLA_EXAMEN)
    if responder is None:
        try:
            import ollama
        except Exception:
            return {"tema": tema, "total": len(ejercicios),
                    "aciertos": 0, "minimo": EXAMEN_MINIMO,
                    "pasa": False, "semilla_examen": SEMILLA_EXAMEN,
                    "semilla_entrenamiento": SEMILLA_ENTRENAMIENTO,
                    "error": ("Sin Ollama no hay examen: no se inventa "
                              "un 50/50.")}
        def responder(pregunta: str) -> str:
            try:
                respuesta = ollama.chat(
                    model="qwen3.5:4b",
                    messages=[{"role": "system", "content": (
                        "Responde solo con el número, sin palabras.")},
                              {"role": "user", "content": pregunta}],
                    think=False, options={"temperature": 0})
                return respuesta["message"]["content"]
            except Exception as error:  # noqa: BLE001
                return f"ERROR: {error}"
    aciertos = 0
    fallos = []
    def _pregunta_signos(a: int, b: int) -> str:
        op = "+" if b >= 0 else "-"
        return f"¿cuánto es {a}{op}{abs(b)}?"
    operador = ("/" if tema == "dividir_con_resto" else
                "x" if "multiplicar" in tema else
                "-" if "resta" in tema else "+")
    for a, b, esperado in ejercicios:
        if tema == "signos":
            pregunta = _pregunta_signos(a, b)
        elif tema == "dividir_con_resto":
            pregunta = f"¿cuánto es {a}/{b} con resto?"
        else:
            pregunta = f"¿cuánto es {a}{operador}{b}?"
        texto = responder(pregunta)
        if tema == "dividir_con_resto":
            resultado = extraer_cociente_resto(texto)
        else:
            numeros = re.findall(r"-?\d+", str(texto))
            resultado = int(numeros[-1]) if numeros else None
        if resultado == esperado:
            aciertos += 1
        else:
            if tema == "dividir_con_resto":
                ejercicio_txt = f"{a}/{b} con resto"
                esperado_json = {"cociente": esperado[0],
                                 "resto": esperado[1]}
                dijo_json = ({"cociente": resultado[0],
                              "resto": resultado[1]}
                             if resultado is not None else None)
            else:
                ejercicio_txt = (_pregunta_signos(a, b)
                                 if tema == "signos" else
                                 f"{a}{operador}{b}")
                esperado_json = esperado
                dijo_json = resultado
            fallos.append({"ejercicio": ejercicio_txt,
                           "esperado": esperado_json,
                           "dijo": dijo_json})
    return {"tema": tema, "total": len(ejercicios),
            "aciertos": aciertos, "minimo": EXAMEN_MINIMO,
            "pasa": aciertos >= EXAMEN_MINIMO,
            "semilla_examen": SEMILLA_EXAMEN,
            "semilla_entrenamiento": SEMILLA_ENTRENAMIENTO,
            "fallos": fallos,
            "nota": ("Examen del modelo, con clave de Python. "
                     "Ciego: semilla distinta y sin números entrenados.")}


def entrenar(tema: str = "suma", carpeta: Path = None) -> dict:
    """Entrenar de verdad, con guarda.

    Si faltan los requisitos (torch, peft, GPU), NO entrena
    y lo dice claro, sin crear ningún peso falso. Si están
    todos, devuelve que está listo para correr el
    entrenamiento real, que es un paso largo y se corre
    aparte, con el examen ciego antes y después, y con
    reversión a lora_antes/ si el examen empeora.
    """
    requisitos = verificar_requisitos()
    if not requisitos["listo_para_entrenar"]:
        return {"estado": "no_entrenado", "tema": tema,
                "falta": requisitos["falta"],
                "gpu_disponible": requisitos["gpu_disponible"],
                "motivo": ("Faltan requisitos para entrenar de verdad. "
                           "No se creó ningún peso falso. Usa "
                           "preparar_entrenamiento() y elige la ruta "
                           "con Rubén: WSL2 o Colab."),
                "entrenado": False}
    return {"estado": "listo_para_entrenar", "tema": tema,
            "entrenado": False,
            "motivo": ("Requisitos presentes. El entrenamiento real "
                       "es un paso largo y se corre aparte, con el "
                       "examen ciego antes y después."),
            "siguiente_paso": ("Corre el entrenamiento con los datos "
                               "de datos_entrenamiento_<tema>.jsonl y "
                               "la configuración de lora_config.json, "
                               "y luego examen_ciego().")}


def revertir_si_empeora(antes: dict, despues: dict) -> dict:
    """Decide si quedarse con el cambio o revertir.

    Si el examen después es peor que antes, se revierte al
    LoRA anterior (lora_antes/) y se anota. Si mejora o
    queda igual, se queda el nuevo. No borra la copia
    anterior: revertir es volver a ella, no esconderla.
    """
    if despues.get("aciertos", 0) < antes.get("aciertos", 0):
        return {"decision": "revertir",
                "motivo": (f"El examen empeoró: antes "
                           f"{antes.get('aciertos')}, después "
                           f"{despues.get('aciertos')}. Se vuelve "
                           "al LoRA anterior en lora_antes/."),
                "revertido": True}
    return {"decision": "quedarse_con_el_nuevo",
            "motivo": (f"El examen no empeoró: antes "
                       f"{antes.get('aciertos')}, después "
                       f"{despues.get('aciertos')}."),
            "revertido": False}


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama, sin GPU y sin
    tocar Lira 2.0.

    Con el episodio del negativo grande: verifica que los
    ejercicios son nuevos y con clave, que los datos se
    preparan sin entrenar, que los requisitos se revisan sin
    instalar nada, que preparar deja la copia anterior y la
    configuración, que el examen ciego pasa 50/50, que
    entrenar() se niega sin requisitos y no crea pesos falsos,
    que revertir decide bien, y que sesion.jsonl queda intacta.
    """
    import hashlib
    import tempfile

    print("Prueba de aprendizaje.py (en carpeta temporal)...")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sesion = base / "sesion.jsonl"
        sesion.write_text(
            '{"fecha": "2026-12-05T12:00:00", "tipo": "usuario", '
            '"texto": "¿cuánto es 587965482-5487931875?"}\n',
            encoding="utf-8")
        hash_antes = hashlib.sha256(sesion.read_bytes()).hexdigest()
        (base / "episodios.jsonl").write_text(
            '{"pregunta": "587965482-5487931875", '
            '"resultado": -4899966393}\n', encoding="utf-8")
        (base / "procedimientos.json").write_text(
            json.dumps({"suma": {"pasos": ["Suma las unidades.",
                                           "Suma las decenas."],
                                 "fecha": "2026-12-05"}},
                       ensure_ascii=False), encoding="utf-8")

        # 1. Ejercicios nuevos, con clave, sin repetir lo visto.
        ejercicios = generar_ejercicios("suma", n=50,
                                        numeros_vistos={587965482, 5487931875})
        assert len(ejercicios) == 50, ejercicios
        assert all(a + b == esperado for a, b, esperado in ejercicios)
        assert all(587965482 not in (a, b) for a, b, _ in ejercicios)
        print("  OK: 50 ejercicios nuevos, con clave, sin repetir lo visto.")

        # 1b. División con resto: clave por pareja y cierre explícito.
        ejercicios_resto = generar_ejercicios(
            "dividir_con_resto", n=50, semilla=SEMILLA_EXAMEN)
        assert len(ejercicios_resto) == 50
        assert all(divmod(a, b) == esperado and esperado[1] != 0
                   for a, b, esperado in ejercicios_resto)
        assert extraer_cociente_resto(
            "pasos... Respuesta: cociente 17, resto 2") == (17, 2)
        assert extraer_cociente_resto("Respuesta: 17, 2") is None
        def _divide(pregunta: str) -> str:
            aa, bb = [int(x) for x in re.findall(r"\d+", pregunta)]
            qq, rr = divmod(aa, bb)
            return f"Respuesta: cociente {qq}, resto {rr}"
        examen_resto = examen_ciego(
            "dividir_con_resto", carpeta=base, responder=_divide)
        assert examen_resto["aciertos"] == 50, examen_resto
        print("  OK: división con resto califica cociente y resto.")

        # 2. Datos de entrenamiento: se preparan, no se entrena.
        datos = generar_datos_entrenamiento("suma", n=20, carpeta=base)
        assert datos["datos"] == 20, datos
        lineas = (base / "datos_entrenamiento_suma.jsonl").read_text(
            encoding="utf-8").strip().splitlines()
        assert len(lineas) == 20
        assert json.loads(lineas[0])["respuesta"] != ""
        print("  OK: datos preparados (20), sin entrenar nada.")

        # 3. Requisitos: se revisan, no se instala nada.
        req = verificar_requisitos()
        assert "torch" in req["hay"] and "falta" in req
        print(f"  OK: requisitos revisados, falta: {req['falta'] or 'nada'}.")

        # 4. Preparar: copia anterior, configuración y datos.
        plan = preparar_entrenamiento("suma", carpeta=base)
        assert (base / "lora_antes" / "PENDIENTE.txt").exists()
        assert (base / "lora_config.json").exists()
        assert plan["ruta_pendiente"] != ""
        print("  OK: preparar deja copia anterior, configuración y datos.")

        # 5. Examen ciego del modelo: con un respondedor que
        # calcula bien, 50/50. Sin respondedor y sin Ollama, no
        # inventa: dice que no hay examen. (Antes esta prueba
        # pedía 50/50 sin modelo: esa era la tautología.)
        def _calcula(pregunta: str) -> str:
            numeros = re.findall(r"-?\d+", pregunta)
            return str(int(numeros[0]) + int(numeros[1]))
        examen = examen_ciego("suma", carpeta=base, responder=_calcula)
        assert examen["total"] == 50 and examen["aciertos"] >= 45, examen
        print(f"  OK: examen ciego {examen['aciertos']}/50 (mínimo 45).")
        sin_modelo = examen_ciego("suma", carpeta=base)
        assert "error" in sin_modelo and sin_modelo["aciertos"] == 0
        print("  OK: sin Ollama, el examen no inventa un 50/50.")

        # 6. Entrenar sin requisitos: se niega, no crea pesos falsos.
        resultado = entrenar("suma", carpeta=base)
        assert resultado["entrenado"] is False, resultado
        assert not (base / "lora_sumar").exists()
        print(f"  OK: entrenar() se niega sin requisitos "
              f"({resultado['estado']}), no crea pesos falsos.")

        # 7. Revertir si empeora, quedarse si no empeora.
        assert revertir_si_empeora(
            {"aciertos": 45}, {"aciertos": 40})["decision"] == "revertir"
        assert revertir_si_empeora(
            {"aciertos": 45}, {"aciertos": 47})["decision"] == \
            "quedarse_con_el_nuevo"
        print("  OK: revertir decide bien, según el examen.")

        # 8. sesion.jsonl intacta.
        hash_despues = hashlib.sha256(sesion.read_bytes()).hexdigest()
        assert hash_antes == hash_despues, "sesion.jsonl cambió"
        print("  OK: sesion.jsonl intacta (mismo hash antes y después).")

    # El examen ciego ya no es tautológico: con un respondedor
    # que siempre dice 0, tiene que fallar; con uno que calcula
    # bien, tiene que pasar. Y nunca repite los entrenados.
    def _siempre_cero(pregunta: str) -> str:
        return "0"
    examen_malo = examen_ciego("suma", base, _siempre_cero)
    assert examen_malo["aciertos"] == 0, examen_malo
    assert examen_malo["pasa"] is False
    assert examen_malo["semilla_examen"] != \
        examen_malo["semilla_entrenamiento"]
    def _calcula_bien(pregunta: str) -> str:
        numeros = re.findall(r"-?\d+", pregunta)
        a, b = int(numeros[0]), int(numeros[1])
        return str(a + b if "+" in pregunta else a - b)
    examen_bueno = examen_ciego("suma", base, _calcula_bien)
    assert examen_bueno["aciertos"] == examen_bueno["total"], examen_bueno
    assert examen_bueno["pasa"] is True
    # Sin números entrenados que repetir: el examen no usa los
    # del archivo de entrenamiento.
    entrenados = _numeros_entrenados("suma", base)
    ejercicios = generar_ejercicios(
        "suma", n=EXAMEN_N, numeros_vistos=entrenados,
        semilla=SEMILLA_EXAMEN)
    assert all(a not in entrenados and b not in entrenados
               for a, b, _ in ejercicios)
    print("  OK: el examen ciego falla con 0 bien y pasa con todo "
          "bien: ya no es tautológico, y no repite lo entrenado.")
    print("Prueba superada: el entrenador prepara, examina y "
          "revierte, sin fingir que entrenó.")


if __name__ == "__main__":
    _prueba()
