# Compactación del bebé IA — Pieza 4 del Frankenstein
# Diseño en niveles-de-memoria-diseno.md, sección 4.
# Módulo: compactar.py. Vive junto a sesion.py, memoria.py y
# consolidar.py, en la carpeta Lira 2.0.
#
# QUÉ HACE, EN UNA FRASE:
#   Cuando la cabeza del momento se llena, poda lo viejo de
#   cada nivel según lo que ese nivel necesita, sin borrar
#   la memoria de verdad.
#
# REGLA DE ORO — PODAR EL CONTEXTO NO ES BORRAR LA MEMORIA:
#   Lo que se poda de la cabeza del momento ya está guardado
#   en su nivel, o ya se convirtió en regla, o ya quedó en
#   sesion.jsonl. Si algo no está guardado en ningún nivel,
#   la compactación no lo toca.
#
# CÓMO PODA CADA NIVEL (tabla del diseño, sección 4):
#   1. Trabajo: poda resultados viejos de herramientas y turnos
#      viejos de esta charla. Resume en una línea corta lo que
#      se habló, para seguir la charla. NUNCA toca la pregunta
#      actual ni la última respuesta.
#   2. Episódica: NO poda directamente. Los episodios crudos
#      solo se borran en la consolidación, cuando ya se
#      convirtieron en regla. Aquí solo se informa: si hay
#      episodios pendientes, hay que dormir al bebé, no podar.
#   3. Semántica: NO poda reglas. Ninguna regla se borra por
#      vieja; solo se corrige si falla. Si dos reglas dicen lo
#      mismo, se fusionan en una, con los ejemplos de las dos.
#   4. Procedimental: NO poda nada en los pesos. El LoRA no se
#      poda, y el LoRA anterior (lora_antes/) tampoco. Solo se
#      quitan pasos repetidos del texto del procedimiento.
#   5. Relacional: NO poda nada. Ninguna ficha de persona se
#      borra. Si un gusto cambió, se actualiza con
#      actualizar_perfil(), no se resume ni se borra.
#
# ARCHIVO QUE NUNCA TOCA: sesion.jsonl. El diario completo
# queda intacto, siempre. La compactación no reescribe ni
# borra líneas de sesion.jsonl, ni siquiera las viejas.
#
# NO LLAMA AL MODELO: el resumen del nivel 1 es una plantilla
# en Python (cuántos turnos, qué temas, qué herramienta se usó),
# no una llamada a qwen. Compactar no gasta tokens.
#
# ORDEN: la compactación va DESPUÉS de la consolidación, a
# propósito. Si hubiera ido antes, habría podado los episodios
# que la consolidación necesitaba para extraer la regla.

import json
import re
from pathlib import Path

import memoria

CARPETA = Path(__file__).parent
ARCHIVO_SESION = CARPETA / "sesion.jsonl"

# Nivel 1: cuántos mensajes se guardan como mucho en la cabeza
# del momento. El resto viejo se resume, no se guarda en archivo.
# 12 desde 2026-12-06 (pieza 12): la memoria de trabajo
# acompaña al cuaderno, que es el que manda.
MAX_MENSAJES_TRABAJO = 12


def _normalizar_regla(texto: str) -> str:
    """Deja una regla en minúsculas, sin puntuación ni espacios
    de más, para comparar si dos reglas dicen lo mismo."""
    texto = texto.lower().strip()
    texto = re.sub(r"[^a-z0-9áéíóúñ ]+", "", texto)
    return re.sub(r"\s+", " ", texto)


def _resumen_trabajo(mensajes: list) -> str:
    """Resumen corto y sin modelo de lo que se habló, para seguir
    la charla después de podar. Solo cuenta turnos, temas y la
    última herramienta usada. No inventa nada."""
    preguntas = [m.get("content", "") for m in mensajes
                 if m.get("role") == "user"]
    herramientas = [m.get("content", "") for m in mensajes
                    if m.get("role") == "tool"]
    temas = []
    texto_junto = " ".join(preguntas).lower()
    if "+" in texto_junto or "sum" in texto_junto:
        temas.append("sumas")
    if "-" in texto_junto or "rest" in texto_junto:
        temas.append("restas")
    if not temas:
        temas.append("charla")
    resumen = (f"Resumen de lo podado: {len(preguntas)} preguntas "
               f"de {' y '.join(temas)}")
    # Pieza 12: el resumen guarda también el cuaderno, para que
    # los pasos ya hechos no se pierdan al podar la charla.
    try:
        from cuaderno import texto_estado as _estado_cuaderno
        _estado = _estado_cuaderno()
        if _estado:
            resumen += f" Cuaderno: {_estado}"
    except Exception:
        pass
    if herramientas:
        resumen += f"; última herramienta usada: {herramientas[-1]}"
    resumen += ". Lo importante ya quedó en sesion.jsonl."
    return resumen


# ---- Nivel 1: trabajo / corto plazo ----

def compactar_trabajo(mensajes: list) -> dict:
    """Poda la lista `mensajes` de esta charla, en memoria.

    Guarda: el mensaje de sistema, la pregunta actual y la
    última respuesta. Poda: los turnos viejos del medio y los
    resultados viejos de herramientas. En su lugar deja un
    resumen corto en una línea, para seguir la charla.

    No toca ningún archivo. Devuelve la lista nueva y lo que
    se podó, para que el agente la use en el siguiente turno.
    """
    if len(mensajes) <= MAX_MENSAJES_TRABAJO:
        return {"mensajes": list(mensajes), "podados": 0,
                "resumen": None,
                "nota": "Cabe todo, no se podó nada."}
    sistema = [m for m in mensajes if m.get("role") == "system"]
    resto = [m for m in mensajes if m.get("role") != "system"]
    # La pregunta actual y la última respuesta no se tocan nunca.
    # En una lista de charla, son los dos últimos mensajes.
    guardar = resto[-2:] if len(resto) >= 2 else resto
    podados = resto[:-2] if len(resto) >= 2 else []
    resumen = _resumen_trabajo(podados)
    mensajes_nuevos = sistema + [
        {"role": "system", "content": resumen}] + guardar
    return {"mensajes": mensajes_nuevos,
            "podados": len(podados), "resumen": resumen,
            "nota": "Pregunta actual y última respuesta intactas."}


# ---- Nivel 2: episódica ----

def compactar_episodica(carpeta: Path = None) -> dict:
    """La episódica NO se poda aquí. Solo la consolidación
    borra episodios crudos, y solo cuando ya se convirtieron
    en regla. Esta función solo cuenta cuántos episodios hay
    pendientes y dice si toca dormir al bebé.

    No borra nada de episodios.jsonl. No toca sesion.jsonl.
    """
    base = Path(carpeta) if carpeta else CARPETA
    memoria.ARCHIVO_EPISODIOS = base / "episodios.jsonl"
    episodios = memoria.leer_episodios()
    pendientes = [ep for ep in episodios
                  if not str(ep.get("verificacion", "")).startswith("confirmado:")]
    return {"episodios": len(episodios),
            "pendientes_sin_verificar": len(pendientes),
            "podados": 0,
            "nota": ("La episódica no se poda aquí. Si hay episodios "
                     "pendientes, corre consolidar(modo='a_dormir'), "
                     "no compactar.")}


# ---- Nivel 3: semántica ----

def compactar_semantica(carpeta: Path = None) -> dict:
    """Fusiona reglas que dicen lo mismo, sin borrar ninguna
    regla por vieja. Si dos reglas son iguales al normalizarlas,
    queda la primera, con los ejemplos de las dos, y la segunda
    queda guardada como fusionada, no se esconde.

    No borra reglas. No toca sesion.jsonl.
    """
    base = Path(carpeta) if carpeta else CARPETA
    memoria.ARCHIVO_REGLAS = base / "reglas.json"
    reglas = memoria.leer_reglas()
    vistas = {}
    fusionadas = []
    reglas_nuevas = []
    for regla in reglas:
        clave = _normalizar_regla(regla.get("regla", ""))
        if clave in vistas:
            primera = vistas[clave]
            ejemplos = list(primera.get("ejemplos", []))
            for ej in regla.get("ejemplos", []):
                if ej not in ejemplos:
                    ejemplos.append(ej)
            primera["ejemplos"] = ejemplos
            primera.setdefault("fusionada_con", []).append(
                regla.get("numero"))
            primera["regla_anterior"] = primera.get(
                "regla_anterior", regla.get("regla"))
            fusionadas.append(regla.get("numero"))
            continue
        vistas[clave] = regla
        reglas_nuevas.append(regla)
    if fusionadas:
        with (base / "reglas.json").open("w", encoding="utf-8") as f:
            json.dump(reglas_nuevas, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return {"reglas": len(reglas_nuevas),
            "fusionadas": fusionadas, "podados": 0,
            "nota": ("Ninguna regla se borró por vieja. Solo se "
                     "fusionaron las que decían lo mismo.")}


# Un procedimiento es largo cuando tiene más de 6 pasos: a
# partir de ahí, el bebé se pierde en el texto. El resumen
# agrupa los pasos seguidos con la misma acción, sin modelo.
PASOS_LARGOS = 6


def _accion_de(paso: str) -> str:
    """La acción de un paso: su primera palabra, en minúsculas."""
    palabras = str(paso).strip().split()
    return palabras[0].lower().strip(".,;:") if palabras else ""


def resumir_procedimiento(pasos: list) -> list:
    """Resume un procedimiento largo, sin perder el original.

    Agrupa pasos seguidos con la misma acción en uno solo
    ("Suma las unidades / Suma las decenas / Suma las centenas"
    -> "Suma, columna por columna, de derecha a izquierda.").
    Pasos con acciones distintas se quedan como están. Con 6
    pasos o menos, no se resume: ya es corto.
    """
    if len(pasos) <= PASOS_LARGOS:
        return list(pasos)
    resumen = []
    grupo = []
    for paso in pasos:
        if grupo and _accion_de(paso) != _accion_de(grupo[0]):
            resumen.append(_juntar_grupo(grupo))
            grupo = []
        grupo.append(paso)
    if grupo:
        resumen.append(_juntar_grupo(grupo))
    return resumen


def _juntar_grupo(grupo: list) -> str:
    """Un grupo de pasos con la misma acción, en una frase."""
    if len(grupo) == 1:
        return grupo[0]
    accion = _accion_de(grupo[0])
    return (f"{accion.capitalize()}, columna por columna, "
            f"de derecha a izquierda ({len(grupo)} pasos: "
            f"{grupo[0]} ... {grupo[-1]})")


# ---- Nivel 4: procedimental ----

def compactar_procedimental(carpeta: Path = None) -> dict:
    """Quita pasos repetidos y resume los procedimientos largos
    en procedimientos.json. No toca los pesos: el LoRA no se
    poda, y la copia anterior en lora_antes/ tampoco. El
    original de un procedimiento resumido queda en
    `pasos_originales`, nunca se pierde.

    No borra procedimientos. No toca sesion.jsonl.
    """
    base = Path(carpeta) if carpeta else CARPETA
    memoria.ARCHIVO_PROCEDIMIENTOS = base / "procedimientos.json"
    procedimientos = memoria._leer_diccionario_json(
        base / "procedimientos.json")
    quitados = {}
    resumidos = {}
    cambio = False
    for nombre, proc in procedimientos.items():
        pasos = proc.get("pasos", [])
        vistos = []
        for paso in pasos:
            if paso not in vistos:
                vistos.append(paso)
        if len(vistos) != len(pasos):
            quitados[nombre] = len(pasos) - len(vistos)
            proc["pasos"] = vistos
            cambio = True
        if not proc.get("resumido") and len(proc.get("pasos", [])) \
                > PASOS_LARGOS:
            proc["pasos_originales"] = list(proc["pasos"])
            proc["pasos"] = resumir_procedimiento(proc["pasos"])
            proc["resumido"] = True
            from datetime import datetime
            proc["fecha_resumen"] = datetime.now().isoformat(
                timespec="seconds")
            resumidos[nombre] = (len(proc["pasos_originales"]),
                                 len(proc["pasos"]))
            cambio = True
    if cambio:
        memoria._escribir_json(base / "procedimientos.json",
                               procedimientos)
    return {"procedimientos": len(procedimientos),
            "pasos_repetidos_quitados": quitados,
            "procedimientos_resumidos": resumidos, "podados": 0,
            "nota": ("El LoRA no se podó. Se quitaron pasos "
                     "repetidos y se resumieron los procedimientos "
                     "largos, guardando el original.")}


# ---- Nivel 5: relacional ----

def compactar_relacional(carpeta: Path = None) -> dict:
    """La relacional NO se poda. Ninguna ficha de persona se
    borra. Si un gusto cambió, se actualiza con
    actualizar_perfil(), no se resume ni se borra.

    No toca perfil.json. No toca sesion.jsonl.
    """
    base = Path(carpeta) if carpeta else CARPETA
    memoria.ARCHIVO_PERFIL = base / "perfil.json"
    perfil = memoria._leer_diccionario_json(base / "perfil.json")
    return {"personas": list(perfil.keys()), "podados": 0,
            "nota": ("Ninguna ficha se borró. Para cambiar un gusto, "
                     "usa actualizar_perfil(), que guarda lo anterior.")}


# ---- Compactar todo, nivel por nivel ----

def compactar(mensajes: list = None, carpeta: Path = None) -> dict:
    """Compacta los 5 niveles, uno por uno, en el orden del diseño.

    mensajes: la lista de trabajo de esta charla (nivel 1), si
    se quiere podar. Si no se pasa, el nivel 1 se salta.
    Devuelve lo que hizo cada nivel, sin tocar sesion.jsonl.
    """
    resultado = {}
    if mensajes is not None:
        resultado["trabajo"] = compactar_trabajo(mensajes)
    resultado["episodica"] = compactar_episodica(carpeta)
    resultado["semantica"] = compactar_semantica(carpeta)
    resultado["procedimental"] = compactar_procedimental(carpeta)
    resultado["relacional"] = compactar_relacional(carpeta)
    resultado["nota"] = "sesion.jsonl no se tocó nunca."
    return resultado


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin tocar Lira 2.0.

    Con una charla larga, una regla duplicada, un procedimiento
    con un paso repetido y una ficha de Rubén: verifica que el
    nivel 1 poda lo viejo y guarda la pregunta actual y la última
    respuesta, que los niveles 2 y 5 no borran nada, que el nivel
    3 fusiona sin borrar, que el nivel 4 solo quita el paso
    repetido, y que sesion.jsonl queda byte a byte igual.
    """
    import hashlib
    import tempfile

    print("Prueba de compactar.py (en carpeta temporal)...")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        # Diario completo: dos líneas, con su hash antes y después.
        sesion = base / "sesion.jsonl"
        sesion.write_text(
            '{"fecha": "2026-12-05T12:00:00", "tipo": "usuario", '
            '"texto": "¿cuánto es 7+5?"}\n'
            '{"fecha": "2026-12-05T12:00:01", "tipo": "bebe", '
            '"texto": "Son 12."}\n', encoding="utf-8")
        hash_antes = hashlib.sha256(sesion.read_bytes()).hexdigest()

        # 1. Nivel 1: charla larga, 12 mensajes.
        mensajes = [{"role": "system", "content": "Eres un bebé IA."}]
        for i in range(5):
            mensajes.append({"role": "user",
                             "content": f"¿cuánto es {i}+{i}?"})
            mensajes.append({"role": "tool",
                             "content": str(i + i)})
            mensajes.append({"role": "assistant",
                             "content": f"Son {i + i}."})
        mensajes.append({"role": "user",
                         "content": "¿cuánto es 87-74?"})
        mensajes.append({"role": "assistant", "content": "Son 13."})
        trabajo = compactar_trabajo(mensajes)
        assert trabajo["podados"] > 0, trabajo
        assert trabajo["mensajes"][-2]["content"] == "¿cuánto es 87-74?"
        assert trabajo["mensajes"][-1]["content"] == "Son 13."
        assert trabajo["resumen"] is not None
        assert len(trabajo["mensajes"]) <= MAX_MENSAJES_TRABAJO + 1
        print(f"  OK: trabajo podó {trabajo['podados']} mensajes viejos, "
              "guardó la pregunta actual y la última respuesta.")

        # 2. Nivel 1, charla corta: no poda nada.
        cortos = [{"role": "system", "content": "Eres un bebé IA."},
                  {"role": "user", "content": "¿cuánto es 2+2?"}]
        assert compactar_trabajo(cortos)["podados"] == 0
        print("  OK: trabajo corto no se poda.")

        # 3. Nivel 2: no borra episodios, solo cuenta pendientes.
        (base / "episodios.jsonl").write_text(
            '{"pregunta": "7+5", "verificacion": ""}\n'
            '{"pregunta": "100-250", "verificacion": "confirmado: herramienta"}\n'
            '{"pregunta": "8-5", "verificacion": "sin confirmar"}\n',
            encoding="utf-8")
        epi = compactar_episodica(base)
        assert epi["podados"] == 0 and epi["episodios"] == 3
        # 2 pendientes: el vacío y el "sin confirmar" (que antes
        # pasaba como verificado por la subcadena "confirm").
        assert epi["pendientes_sin_verificar"] == 2
        assert len((base / "episodios.jsonl").read_text(
            encoding="utf-8").strip().splitlines()) == 3
        print("  OK: episódica no borra nada, cuenta 2 pendientes.")

        # 4. Nivel 3: fusiona la regla duplicada, sin borrar por vieja.
        reglas = [
            {"numero": 1, "regla": "Restar un número mayor da negativo.",
             "ejemplos": ["100-250"], "fecha": "2026-12-05",
             "usos": 0, "fallos": 0},
            {"numero": 2, "regla": "Restar un número mayor da negativo",
             "ejemplos": ["7-10"], "fecha": "2026-12-05",
             "usos": 0, "fallos": 0},
        ]
        (base / "reglas.json").write_text(
            json.dumps(reglas, ensure_ascii=False), encoding="utf-8")
        sem = compactar_semantica(base)
        assert sem["fusionadas"] == [2], sem
        assert sem["reglas"] == 1
        guardadas = json.loads((base / "reglas.json").read_text(
            encoding="utf-8"))
        assert guardadas[0]["ejemplos"] == ["100-250", "7-10"]
        print("  OK: semántica fusionó la regla duplicada, con los "
              "ejemplos de las dos.")

        # 5. Nivel 4: solo quita el paso repetido, no toca el LoRA.
        (base / "procedimientos.json").write_text(
            json.dumps({"suma": {"pasos": ["Suma las unidades.",
                                           "Suma las decenas.",
                                           "Suma las unidades."],
                                 "fecha": "2026-12-05"}},
                       ensure_ascii=False), encoding="utf-8")
        (base / "lora_antes").mkdir(exist_ok=True)
        (base / "lora_antes" / "PENDIENTE.txt").write_text(
            "copia anterior", encoding="utf-8")
        pro = compactar_procedimental(base)
        assert pro["pasos_repetidos_quitados"] == {"suma": 1}, pro
        assert (base / "lora_antes" / "PENDIENTE.txt").read_text(
            encoding="utf-8") == "copia anterior"
        print("  OK: procedimental quitó 1 paso repetido, LoRA intacto.")

        # 5b. Nivel 4: un procedimiento largo se resume, sin
        # perder el original. (En tu laptop los procedimientos
        # reales son cortos: 3 y 2 pasos. Este es de prueba.)
        largo = {"suma_larga": {
            "pasos": ["Suma las unidades.", "Suma las decenas.",
                      "Suma las centenas.", "Suma los millares.",
                      "Suma las decenas de millar.",
                      "Suma las centenas de millar.",
                      "Escribe el resultado."],
            "fecha": "2026-12-06"}}
        (base / "procedimientos.json").write_text(
            json.dumps(largo, ensure_ascii=False), encoding="utf-8")
        pro2 = compactar_procedimental(base)
        assert pro2["procedimientos_resumidos"] == \
            {"suma_larga": (7, 2)}, pro2
        guardado = json.loads((base / "procedimientos.json").read_text(
            encoding="utf-8"))
        assert guardado["suma_larga"]["resumido"] is True
        assert len(guardado["suma_larga"]["pasos_originales"]) == 7
        assert len(guardado["suma_larga"]["pasos"]) == 2
        assert "columna por columna" in guardado["suma_larga"]["pasos"][0]
        print("  OK: procedimental resumió 7 pasos en 2, con el "
              "original guardado.")
        # Y no se vuelve a resumir: el resumen no se re-resume.
        pro3 = compactar_procedimental(base)
        assert pro3["procedimientos_resumidos"] == {}, pro3
        print("  OK: un procedimiento ya resumido no se vuelve a resumir.")

        # 6. Nivel 5: no borra fichas.
        (base / "perfil.json").write_text(
            json.dumps({"Rubén": {"nombre": "Rubén",
                                  "le_gusta": "que el bebé use la "
                                              "calculadora"}},
                       ensure_ascii=False), encoding="utf-8")
        rel = compactar_relacional(base)
        assert rel["personas"] == ["Rubén"] and rel["podados"] == 0
        print("  OK: relacional no borra fichas.")

        # 7. Todo junto, y sesion.jsonl intacta.
        todo = compactar(mensajes, base)
        assert todo["nota"] == "sesion.jsonl no se tocó nunca."
        hash_despues = hashlib.sha256(sesion.read_bytes()).hexdigest()
        assert hash_antes == hash_despues, "sesion.jsonl cambió"
        print("  OK: compactar() corre los 5 niveles, sesion.jsonl intacta.")

    print("Prueba superada: la compactación poda el contexto, "
          "no la memoria.")


if __name__ == "__main__":
    _prueba()
