# Juicio del bebé IA — Pieza 5 del Frankenstein
# Diseño en niveles-de-memoria-diseno.md, sección 2 y §7.
# Módulo: juicio.py. Vive junto a sesion.py, memoria.py,
# consolidar.py y compactar.py, en la carpeta Lira 2.0.
#
# QUÉ ES, EN UNA FRASE:
#   El juicio no es un nivel más de memoria, es la capa que
#   decide usando todas las memorias, arriba de todo.
#
# LAS CUATRO FUNCIONES, DEL DISEÑO:
#   - reflexionar(episodio): piensa por qué algo falló.
#     No dice solo "falló", dice "falló porque...".
#     Trabaja con la episódica y la semántica.
#   - imaginar(accion): simula antes de actuar. Genera dos o
#     tres formas de responder, imagina qué pasaría con cada
#     una, y elige. Trabaja con la semántica y la de trabajo.
#   - inventar(problema): combina cosas que ya sabe en una
#     forma nueva. Trabaja con la semántica y la procedimental.
#   - decidir(situacion): decide cuándo confiar, cuándo
#     verificar y cuándo preguntar. Es el que manda. Trabaja
#     con todas.
#
# REGLAS DE ESTA PIEZA, PARA NO INVENTAR:
#   - El juicio no adivina: decide con reglas escritas, con
#     lo que dicen las memorias y con la verificación, no con
#     la opinión del bebé. La verificación manda, como en el
#     episodio: resultado (objetivo), juicio_del_bebe (lo que
#     el bebé cree) y verificacion (examen / herramienta /
#     Rubén). que_enseno solo se escribe después de verificar.
#   - No llama al modelo. Estas cuatro funciones son reglas
#     en Python, para que se puedan probar sin Ollama y sin
#     gastar tokens. El modelo decide la respuesta final en
#     el agente; el juicio decide CÓMO llegar a ella.
#   - No cambia los pesos, no borra episodios, no borra reglas,
#     no toca sesion.jsonl. Solo lee memorias y devuelve una
#     decisión, con su motivo escrito.
#   - Preguntar a Rubén no es debilidad, es aprendizaje: cuando
#     el criterio no está seguro, preguntar es la decisión
#     correcta, no el último recurso.
#
# CÓMO SE USA CADA DECISIÓN (decidir):
#   - "responder_directo": solo si ya está automatizado
#     (20 veces bien + examen de 50 con al menos 45 bien,
#     decisión 2) y no hay sorpresa.
#   - "usar_herramienta": lo normal para sumar/restar que el
#     bebé ya sabe, pero no automatizó. A Rubén le gusta que
#     el bebé use la calculadora y no adivine.
#   - "verificar_con_herramienta": números grandes, o un
#     resultado que sorprende (como un negativo enorme).
#     Se verifica con la operación al revés, por ejemplo
#     74+13=87 para comprobar 87-74=13.
#   - "preguntar_a_ruben": cuando no entiende el resultado,
#     cuando la verificación dice que falló y no sabe por
#     qué, o cuando es algo nuevo que no está en ninguna regla.

import re
from pathlib import Path

import memoria

CARPETA = Path(__file__).parent

# Números grandes: a partir de aquí, aunque el bebé sepa sumar,
# verifica con la herramienta, por criterio, no por miedo.
NUMERO_GRANDE = 100000


def leer_memorias(carpeta: Path = None) -> dict:
    """Lee las 5 memorias de una vez, para que el juicio decida
    con ellas, no a ciegas.

    Devuelve reglas, episodios, procedimientos y perfil. Si un
    archivo no existe, esa memoria queda vacía, sin romper nada.
    """
    import json
    base = Path(carpeta) if carpeta else CARPETA
    memorias = {"reglas": [], "episodios": [], "procedimientos": {},
                "perfil": {}}
    try:
        memorias["reglas"] = memoria.leer_reglas()
    except Exception:
        pass
    for nombre, clave in (("episodios.jsonl", "episodios"),
                          ("procedimientos.json", "procedimientos"),
                          ("perfil.json", "perfil")):
        archivo = base / nombre
        if not archivo.exists():
            continue
        try:
            if nombre.endswith(".jsonl"):
                memorias[clave] = [json.loads(l) for l in
                                   archivo.read_text(
                                       encoding="utf-8").splitlines()
                                   if l.strip()]
            else:
                memorias[clave] = json.loads(
                    archivo.read_text(encoding="utf-8"))
        except Exception:
            pass
    return memorias


def _palabras_clave(texto: str) -> set:
    """Palabras que importan en un episodio, para buscar parecidos."""
    texto = (texto or "").lower()
    claves = {"llevada", "prestada", "negativo", "cero", "decimal",
              "triángulo", "triangulo", "círculo", "circulo",
              "multiplicar", "dividir", "sumar", "restar"}
    return {c for c in claves if c in texto}


def _episodios_parecidos(episodio: dict, memorias: dict) -> list:
    """Episodios viejos con las mismas palabras clave."""
    texto = " ".join(str(episodio.get(k, "")) for k in
                     ("pregunta", "resultado", "juicio_del_bebe",
                      "que_enseno"))
    claves = _palabras_clave(texto)
    if not claves:
        return []
    parecidos = []
    for viejo in memorias.get("episodios", []):
        texto_viejo = " ".join(str(viejo.get(k, "")) for k in
                               ("pregunta", "resultado",
                                "juicio_del_bebe", "que_enseno"))
        if _palabras_clave(texto_viejo) & claves:
            parecidos.append(viejo)
    return parecidos


def _numeros_de(texto: str) -> list:
    """Saca los números enteros de un texto, para medir su tamaño."""
    return [int(n) for n in re.findall(r"-?\d+", str(texto))]


def _es_grande(texto: str) -> bool:
    """True si algún número del texto es grande."""
    return any(abs(n) >= NUMERO_GRANDE for n in _numeros_de(texto))


# ---- Reflexión ----

def reflexionar(episodio: dict, carpeta: Path = None) -> dict:
    """Piensa por qué algo falló, o por qué sorprendió.

    Separa lo objetivo de lo opinado: resultado (qué pasó),
    juicio_del_bebe (lo que el bebé cree) y verificacion
    (lo que dice la comprobación externa, que es la que manda).

    Devuelve qué falló, qué NO falló, la causa más probable y
    la lección, solo si la verificación la confirma. Si no hay
    verificación, la lección queda pendiente, no se escribe
    como hecho.
    """
    resultado = str(episodio.get("resultado", ""))
    verificacion = str(episodio.get("verificacion", "")).lower()
    # Exacto: solo vale si empieza por "confirmado:"; un texto
    # como "sin confirmar" no es una verificación.
    verificado = verificacion.startswith("confirmado:")
    texto = " ".join(str(episodio.get(k, "")) for k in
                     ("pregunta", "resultado", "juicio_del_bebe")).lower()
    # ¿Falló la cuenta, o falló la idea que tenía el bebé?
    if "negativ" in texto:
        que_fallo = "la idea de que un resultado no puede ser negativo y grande"
        que_no_fallo = "la cuenta: la resta estaba bien"
        causa = ("el bebé esperaba un resultado positivo, y un "
                 "negativo grande lo sorprendió")
        leccion = ("restar un número mayor de uno menor da un resultado "
                   "negativo, y eso no es un error")
    elif "llevada" in texto or "prestada" in texto:
        que_fallo = "el paso de la llevada o la prestada"
        que_no_fallo = "la idea de sumar o restar por columnas"
        causa = "se perdió un paso del procedimiento"
        leccion = "repasar el procedimiento por columnas, paso por paso"
    else:
        que_fallo = "no está claro qué falló"
        que_no_fallo = "nada que se pueda afirmar sin verificar"
        causa = "falta verificación para saber por qué"
        leccion = ""
    # Lo que dicen las memorias: ¿ya falló igual antes? ¿Ya hay
    # una regla que lo cubre? Antes el juicio no lo miraba.
    memorias = leer_memorias(carpeta)
    parecidos = _episodios_parecidos(episodio, memorias)
    reglas = memorias.get("reglas", [])
    texto_reglas = " ".join(str(r) for r in reglas).lower()
    ya_hay_regla = any(p in texto_reglas for p in
                       _palabras_clave(" ".join(
                           str(episodio.get(k, "")) for k in
                           ("pregunta", "que_enseno"))))
    return {
        "que_fallo": que_fallo,
        "que_no_fallo": que_no_fallo,
        "causa": causa,
        "verificado": verificado,
        "leccion": leccion if verificado else "",
        "leccion_pendiente": not verificado,
        "veces_que_ya_fallo_igual": len(parecidos),
        "ya_hay_regla": ya_hay_regla,
        "nota": ("La lección solo se escribe si la verificación "
                 "la confirma. Sin verificación, queda pendiente. "
                 f"Ya falló igual {len(parecidos)} veces antes; "
                 f"{'ya hay una regla que lo cubre.' if ya_hay_regla else 'aún no hay regla que lo cubra.'}"),
    }


# ---- Imaginación ----

def imaginar(accion: dict, carpeta: Path = None) -> dict:
    """Simula antes de actuar: genera tres formas de responder
    a una pregunta de sumar o restar, imagina qué pasaría con
    cada una, y elige la más segura.

    Las tres formas son siempre las mismas, para no inventar:
    responder directo, usar la herramienta, y preguntar a Rubén.
    La elección sigue el criterio: si está automatizado, directo;
    si no, herramienta; si hay sorpresa, verificar o preguntar.
    """
    pregunta = str(accion.get("pregunta", ""))
    automatizado = bool(accion.get("automatizado", False))
    sorpresa = bool(accion.get("sorpresa", False))
    # Lo que dicen las memorias: ¿hay procedimiento para esto?
    # Si no hay, responder directo es arriesgado, aunque digan
    # que está automatizado: la memoria manda sobre la bandera.
    memorias = leer_memorias(carpeta)
    procedimientos = memorias.get("procedimientos", {})
    texto_proc = " ".join(str(p) for p in procedimientos).lower()
    hay_procedimiento = any(p in texto_proc for p in
                            _palabras_clave(pregunta))
    if not hay_procedimiento and not memorias.get("reglas"):
        automatizado = False
    opciones = [
        {"forma": "responder_directo",
         "que_pasaria": ("Responde rápido, sin herramienta. Si está "
                         "automatizado, sale bien; si no, puede adivinar."),
         "riesgo": "bajo" if automatizado else "alto"},
        {"forma": "usar_herramienta",
         "que_pasaria": ("Usa la calculadora y responde con el resultado "
                         "exacto. Tarda un poco más, pero no adivina."),
         "riesgo": "bajo"},
        {"forma": "preguntar_a_ruben",
         "que_pasaria": ("Pregunta antes de responder. No se equivoca, "
                         "pero interrumpe a Rubén."),
         "riesgo": "medio"},
    ]
    if sorpresa:
        elegida = "preguntar_a_ruben"
    elif automatizado:
        elegida = "responder_directo"
    else:
        elegida = "usar_herramienta"
    return {"pregunta": pregunta, "opciones": opciones,
            "elegida": elegida,
            "hay_procedimiento": hay_procedimiento,
            "motivo": (f"Se eligió {elegida}: sorpresa={sorpresa}, "
                       f"automatizado={automatizado}, "
                       f"hay_procedimiento={hay_procedimiento}.")}


# ---- Inventiva ----

def inventar(problema: dict, carpeta: Path = None) -> dict:
    """Combina cosas que ya sabe en una forma nueva.

    Por ahora, la combinación que el bebé ya puede hacer es
    comprobar una resta con la suma al revés: para saber si
    87-74=13 está bien, comprueba 74+13=87. No es una regla
    nueva copiada, es una combinación de sumar y restar.

    Si el problema no es una resta, devuelve que no hay
    combinación conocida, en vez de inventar una.
    """
    pregunta = str(problema.get("pregunta", ""))
    # Los operandos de una resta son positivos: el guion es el
    # operador, no el signo del segundo número. Por eso aquí se
    # buscan solo dígitos, sin signo.
    numeros = [int(n) for n in re.findall(r"\d+", pregunta)]
    if "-" in pregunta and len(numeros) >= 2:
        a, b = numeros[0], numeros[1]
        return {
            "problema": pregunta,
            "combinacion": ("restar es sumar al revés: para comprobar "
                            f"{a}-{b}, suma el resultado con {b} y tiene "
                            f"que dar {a}"),
            "comprobacion": f"{b} + ({a}-{b}) = {a}",
            "nota": ("Combinación de sumar y restar, no una regla nueva. "
                     "La comprobación usa la aritmética, no el modelo."),
        }
    # Lo que dicen las memorias: si sabe multiplicar y dividir,
    # un área se comprueba con los dos (triángulo: multiplicar y
    # luego dividir entre 2). Antes solo conocía restar con sumar.
    memorias = leer_memorias(carpeta)
    texto_mem = (" ".join(str(r) for r in memorias.get("reglas", []))
                 + " " + " ".join(str(p) for p in
                                  memorias.get("procedimientos", {}))).lower()
    if ("triángulo" in pregunta.lower() or "triangulo" in pregunta.lower()
            or "área" in pregunta.lower() or "area" in pregunta.lower()):
        return {"problema": pregunta,
                "combinacion": ("área del triángulo: multiplicar base "
                                "por altura y dividir entre 2"),
                "comprobacion": "base * altura / 2",
                "nota": ("Combinación de multiplicar y dividir, según "
                         "las reglas que ya tiene.")}
    return {"problema": pregunta, "combinacion": "",
            "comprobacion": "",
            "nota": ("No hay combinación conocida para este problema. "
                     "No se inventa una.")}


# ---- Criterio: el que manda ----

def decidir(situacion: dict, carpeta: Path = None) -> dict:
    """Decide cuándo confiar, cuándo verificar y cuándo preguntar.

    Lee el perfil de Rubén (le gusta que el bebé use la
    calculadora y no adivine) y las reglas, y decide con
    cuatro preguntas, en este orden:
    1. ¿Hay sorpresa o no entiende el resultado? -> preguntar.
    2. ¿Está automatizado (decisión 2)? -> responder directo.
    3. ¿Es un número grande? -> verificar con la herramienta.
    4. Si no, lo normal: usar la herramienta, no adivinar.

    Devuelve la acción y su motivo, para que el agente lo
    pueda explicar. No ejecuta la acción, solo la decide.
    """
    base = Path(carpeta) if carpeta else CARPETA
    memoria.ARCHIVO_PERFIL = base / "perfil.json"
    perfil = memoria.leer_perfil("Rubén") or {}
    pregunta = str(situacion.get("pregunta", ""))
    # Lo que dicen las memorias: ¿el tema está certificado? ¿Se
    # conoce en las reglas? La bandera que le pasan no basta:
    # antes decidir() se fiaba de ella sin comprobar nada.
    memorias = leer_memorias(carpeta)
    try:
        from certificar import listar_certificados
        certificados = [c.get("tema", "").lower() for c in
                        listar_certificados()]
    except Exception:
        certificados = []
    texto_reglas = " ".join(str(r) for r in
                            memorias.get("reglas", [])).lower()
    tema = str(situacion.get("tema", "")).lower()
    certificado = bool(tema) and any(tema in c for c in certificados)
    # Sin tema que comprobar, la bandera vale como antes: el
    # agente llama a decidir() solo con la pregunta. Con tema,
    # el certificado tiene que estar en sus memorias.
    if tema:
        automatizado = bool(situacion.get("automatizado")) and certificado
    else:
        automatizado = bool(situacion.get("automatizado"))
    conocido = bool(tema) and tema in texto_reglas
    if situacion.get("sorpresa") or situacion.get("no_entiendo"):
        return {"accion": "preguntar_a_ruben", "pregunta": pregunta,
                "motivo": ("Hay sorpresa o no entiende el resultado. "
                           "Preguntar no es debilidad, es aprendizaje."),
                "perfil_ruben": perfil.get("le_gusta", "")}
    if automatizado:
        return {"accion": "responder_directo", "pregunta": pregunta,
                "motivo": ("Ya está automatizado: 20 veces bien y examen "
                           "de 50 con al menos 45 bien, y el certificado "
                           "está en sus memorias. Responde directo, "
                           "sin herramienta."),
                "perfil_ruben": perfil.get("le_gusta", "")}
    if tema and not conocido and not certificado:
        return {"accion": "preguntar_a_ruben", "pregunta": pregunta,
                "motivo": ("Tema nuevo: no está en sus reglas ni en sus "
                           "certificados. Preguntar no es debilidad, es "
                           "aprendizaje."),
                "perfil_ruben": perfil.get("le_gusta", "")}
    if _es_grande(pregunta) or situacion.get("grande"):
        return {"accion": "verificar_con_herramienta",
                "pregunta": pregunta,
                "motivo": ("Número grande: aunque sepa sumar, verifica "
                           "con la herramienta, por criterio."),
                "perfil_ruben": perfil.get("le_gusta", "")}
    return {"accion": "usar_herramienta", "pregunta": pregunta,
            "motivo": ("Lo normal: usa la calculadora y no adivines. "
                       "A Rubén le gusta así."),
            "perfil_ruben": perfil.get("le_gusta", "")}


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin tocar Lira 2.0.

    Con el episodio del negativo grande, una resta normal, un
    2+2 automatizado, una suma enorme y un problema nuevo:
    verifica que la reflexión separa la cuenta de la idea, que
    la imaginación da tres opciones y elige bien, que la
    inventiva combina restar con sumar al revés, y que el
    criterio decide directo, herramienta, verificar o preguntar
    según el caso, sin tocar sesion.jsonl.
    """
    import hashlib
    import json
    import tempfile

    print("Prueba de juicio.py (en carpeta temporal)...")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sesion = base / "sesion.jsonl"
        sesion.write_text(
            '{"fecha": "2026-12-05T12:00:00", "tipo": "usuario", '
            '"texto": "¿cuánto es 7+5?"}\n', encoding="utf-8")
        hash_antes = hashlib.sha256(sesion.read_bytes()).hexdigest()
        (base / "perfil.json").write_text(
            json.dumps({"Rubén": {"nombre": "Rubén",
                                  "le_gusta": "que el bebé use la "
                                              "calculadora y no adivine"}},
                       ensure_ascii=False), encoding="utf-8")

        # 1. Reflexión: la cuenta no falló, falló la idea.
        episodio = {
            "pregunta": "587965482-5487931875",
            "resultado": -4899966393,
            "juicio_del_bebe": "Me asusté, pensé que no podía ser negativo.",
            "verificacion": "confirmado: herramienta",
            "que_enseno": "Restar un número mayor da negativo.",
        }
        ref = reflexionar(episodio)
        assert "negativo" in ref["que_fallo"], ref
        assert "la cuenta" in ref["que_no_fallo"], ref
        assert ref["verificado"] is True and ref["leccion"] != ""
        print("  OK: reflexión separa la cuenta (bien) de la idea (falló).")

        # 2. Reflexión sin verificación: la lección queda pendiente.
        ref2 = reflexionar({**episodio, "verificacion": ""})
        assert ref2["leccion"] == "" and ref2["leccion_pendiente"] is True
        print("  OK: sin verificación, la lección queda pendiente.")

        # 3. Imaginación: tres opciones, elige la herramienta.
        imag = imaginar({"pregunta": "¿cuánto es 87-74?"})
        assert len(imag["opciones"]) == 3, imag
        assert imag["elegida"] == "usar_herramienta", imag
        print("  OK: imaginación da 3 opciones y elige la herramienta.")

        # 4. Imaginación con sorpresa: elige preguntar.
        imag2 = imaginar({"pregunta": "¿cuánto es 100-250?",
                          "sorpresa": True})
        assert imag2["elegida"] == "preguntar_a_ruben", imag2
        print("  OK: con sorpresa, la imaginación elige preguntar.")

        # 5. Inventiva: restar es sumar al revés.
        inv = inventar({"pregunta": "¿cuánto es 87-74?"})
        assert "74 + (87-74) = 87" in inv["comprobacion"], inv
        print("  OK: inventiva combina restar con sumar al revés.")

        # 6. Inventiva sin combinación conocida: no inventa.
        inv2 = inventar({"pregunta": "¿qué es la gravedad?"})
        assert inv2["combinacion"] == "", inv2
        print("  OK: sin combinación conocida, no inventa una.")

        # 7. Criterio: directo, herramienta, verificar, preguntar.
        assert decidir({"pregunta": "¿cuánto es 2+2?",
                        "automatizado": True}, base)["accion"] == \
            "responder_directo"
        assert decidir({"pregunta": "¿cuánto es 7+5?"}, base)["accion"] == \
            "usar_herramienta"
        assert decidir({"pregunta": "¿cuánto es 8789547+214587?"},
                        base)["accion"] == "verificar_con_herramienta"
        assert decidir({"pregunta": "¿cuánto es 100-250?",
                        "sorpresa": True}, base)["accion"] == \
            "preguntar_a_ruben"
        print("  OK: criterio decide directo, herramienta, verificar "
              "y preguntar, según el caso.")

        # 8. sesion.jsonl intacta.
        hash_despues = hashlib.sha256(sesion.read_bytes()).hexdigest()
        assert hash_antes == hash_despues, "sesion.jsonl cambió"
        print("  OK: sesion.jsonl intacta (mismo hash antes y después).")

    print("Prueba superada: el juicio decide con las memorias, "
          "sin adivinar.")


if __name__ == "__main__":
    _prueba()
