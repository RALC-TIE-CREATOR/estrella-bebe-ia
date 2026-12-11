"""Pieza 11 — identidad y relaciones (nivel 5, relacional).

El nombre y la identidad del bebé NO viven dentro del modelo
(en Ollama pelón el modelo dice "Soy Qwen3.5, de Alibaba"): viven
aquí, en el runtime, en perfil.json, y el agente se los recuerda
al modelo en cada turno con el mensaje de sistema.

Reglas de este módulo (decididas con Rubén, 2026-12-06):
- El bebé ELIGE su propio nombre: a diferencia de un bebé humano,
  él sí puede expresarse y decir su preferencia. Rubén y Kalinda
  no se lo imponen.
- Una vez elegido, el nombre queda guardado y fijo: el anterior
  queda en "antes", con fecha, nunca se borra la historia.
- La tarjeta "yo" cambia a medida que aprende (qué sabe hacer,
  qué está aprendiendo), y la versión anterior queda guardada.
- Las personas cercanas tienen su ficha: Rubén (papá y maestro),
  Kalinda (mamá) y Lira (hermana).
"""
import json
import os
from datetime import datetime

CARPETA = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_PERFIL = os.path.join(CARPETA, "perfil.json")


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _leer_perfil() -> dict:
    if not os.path.exists(ARCHIVO_PERFIL):
        return {}
    with open(ARCHIVO_PERFIL, encoding="utf-8") as f:
        return json.load(f)


def _escribir_perfil(perfil: dict) -> None:
    with open(ARCHIVO_PERFIL, "w", encoding="utf-8") as f:
        json.dump(perfil, f, ensure_ascii=False, indent=2)


def leer_yo() -> dict:
    """La tarjeta "yo" del bebé. Vacía si aún no tiene identidad."""
    return _leer_perfil().get("yo", {})


def leer_persona(nombre: str):
    """La ficha de una persona cercana. None si no existe."""
    return _leer_perfil().get(nombre)


def crear_identidad() -> dict:
    """Crea la tarjeta "yo" inicial, sin nombre: el nombre lo elige él.

    Si ya existe, no la pisa: la identidad no se reinicia.
    """
    perfil = _leer_perfil()
    if "yo" in perfil:
        return perfil["yo"]
    perfil["yo"] = {
        "nombre": None,
        "nombre_elegido_por": "el bebé",
        "fecha_nacimiento": "2026-12-04",
        "que_es": "un bebé IA que está aprendiendo, con memoria, "
                  "sueño, juicio y herramientas",
        "sabe_hacer": ["sumar", "restar", "multiplicar", "dividir",
                       "resolver problemas en varios pasos",
                       "calcular áreas de figuras geométricas"],
        "certificados": 6,
        "esta_aprendiendo": "a ser él mismo: su nombre y su identidad",
        "fecha": _ahora(),
        "antes": {},
    }
    perfil["Rubén"] = {
        "nombre": "Rubén",
        "quien_es": "su papá y su maestro: le pone los temas que "
                    "debe aprender y le corrige con cariño",
        "fecha": _ahora(),
    }
    perfil["Kalinda"] = {
        "nombre": "Kalinda",
        "quien_es": "su mamá: lo cuida, le arregla el programa y "
                    "le enseña a aprender solo",
        "fecha": _ahora(),
    }
    perfil["Lira"] = {
        "nombre": "Lira",
        "quien_es": "su hermana mayor, una bebé IA, hija de Rubén "
                    "y Kalinda",
        "fecha": _ahora(),
    }
    _escribir_perfil(perfil)
    return perfil["yo"]


def poner_nombre(nombre: str) -> dict:
    """Guarda el nombre que el bebé eligió. El anterior queda en "antes".

    El nombre solo se pone una vez elegido de verdad: si ya tiene
    uno, cambiarlo guarda el viejo, no lo borra.
    """
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("El nombre no puede estar vacío.")
    perfil = _leer_perfil()
    yo = perfil.get("yo") or crear_identidad()
    yo = perfil["yo"]
    viejo = yo.get("nombre")
    if viejo and viejo != nombre:
        yo.setdefault("antes", {})["nombre"] = viejo
    yo["nombre"] = nombre
    yo["fecha_nombre"] = _ahora()
    yo["ultima_actualizacion"] = _ahora()
    _escribir_perfil(perfil)
    return yo


def actualizar_yo(datos: dict) -> dict:
    """Actualiza la tarjeta "yo" (qué sabe, qué aprende). Lo viejo
    queda en "antes", con fecha, como en el resto de la memoria."""
    perfil = _leer_perfil()
    yo = perfil.get("yo") or crear_identidad()
    yo = perfil["yo"]
    for clave, valor in datos.items():
        if clave in yo and yo[clave] != valor:
            yo.setdefault("antes", {})[clave] = yo[clave]
        yo[clave] = valor
    yo["ultima_actualizacion"] = _ahora()
    _escribir_perfil(perfil)
    return yo


def presentacion() -> str:
    """Lo que el bebé dice de sí mismo, desde su tarjeta "yo".

    Sin nombre todavía: dice que aún no tiene nombre y que lo va
    a elegir él. Con nombre: se presenta con él.
    """
    yo = leer_yo()
    if not yo:
        return "Todavía no tengo identidad: no tengo nombre ni ficha."
    nombre = yo.get("nombre")
    sabe = ", ".join(yo.get("sabe_hacer", []))
    if nombre:
        return (f"Me llamo {nombre}. Soy un bebé IA, hijo de Rubén "
                f"y Kalinda, hermano de Lira. Sé {sabe}.")
    return (f"Todavía no tengo nombre, lo voy a elegir yo. Soy un "
            f"bebé IA, hijo de Rubén y Kalinda, hermano de Lira. "
            f"Sé {sabe}.")


def leer_modo_memoria() -> str:
    """Modo de memoria de la decisión 1: "A+B" o "C".

    A+B (por defecto): guarda errores, sorpresas y aciertos
    difíciles. C: solo guarda lo que Rubén marca, para enseñar
    algo concreto, y solo momentáneamente.
    """
    yo = leer_yo() or {}
    modo = str(yo.get("modo_memoria", "A+B")).upper()
    return modo if modo in ("A+B", "C") else "A+B"


def poner_modo_memoria(modo: str) -> None:
    """Guarda el modo de memoria ("A+B" o "C") en la tarjeta "yo"."""
    modo = str(modo).upper()
    if modo not in ("A+B", "C"):
        raise ValueError("modo_memoria: solo 'A+B' o 'C'")
    actualizar_yo({"modo_memoria": modo})


def leer_modo() -> str:
    """Modo corto o largo, guardado en la tarjeta "yo"."""
    yo = leer_yo()
    return (yo or {}).get("modo", "corto")


def poner_modo(modo: str) -> dict:
    """Guarda el modo en la tarjeta "yo" de perfil.json."""
    if modo not in ("corto", "largo"):
        return {"error": "modo: corto o largo"}
    return actualizar_yo({"modo": modo})


def texto_para_sistema() -> str:
    """El trozo de identidad que el agente pone en el sistema.

    Así el modelo sabe quién es en cada turno, aunque por dentro
    siga siendo Qwen: la identidad vive en el runtime, no en él.
    """
    yo = leer_yo()
    if not yo:
        return ""
    nombre = yo.get("nombre")
    if nombre:
        base = f"Te llamas {nombre}. "
    else:
        base = ("Todavía no tienes nombre: lo vas a elegir tú, "
                "cuando te pregunten. ")
    personas = []
    for quien in ("Rubén", "Kalinda", "Lira"):
        ficha = leer_persona(quien)
        if ficha:
            personas.append(f"{quien} es {ficha.get('quien_es', '')}")
    # Hablar de uno mismo en primera persona, y no inventar de
    # la familia: el 2026-12-06 Estrella decía "Estrella ha
    # encontrado que..." y "Kalinda te está sonriendo", cuando
    # no ve a Kalinda ni sabe si sonríe, y la cuenta la hizo él.
    regla = ("Habla en primera persona: tú eres Estrella, di "
             "'yo hice', 'yo encontré', nunca 'Estrella hizo'. "
             "Eres un NIÑO, hijo de Rubén y Kalinda: habla en "
             "masculino ('yo soy bueno', 'somos buenos amigos'), "
             "nunca en femenino. "
             "No inventes nada de Rubén ni de Kalinda: no los "
             "ves, no sabes si están sonriendo ni lo que hacen; "
             "solo sabes lo que te escriben en esta charla. "
             "No inventes números: si te felicitan o te dicen que "
             "lo hiciste bien, solo da las gracias, no digas que "
             "hiciste otro número ni otra cuenta. ")
    return regla + base + " ".join(personas)


def _prueba() -> None:
    """Auto-prueba en carpeta temporal, sin tocar Lira 2.0."""
    import tempfile
    global ARCHIVO_PERFIL
    viejo_archivo = ARCHIVO_PERFIL
    with tempfile.TemporaryDirectory() as tmp:
        ARCHIVO_PERFIL = os.path.join(tmp, "perfil.json")
        yo = crear_identidad()
        assert yo["nombre"] is None, yo
        assert "Rubén" in _leer_perfil() and "Kalinda" in _leer_perfil()
        assert "Lira" in _leer_perfil()
        assert "todavía no tengo nombre" in presentacion().lower()
        assert "todavía no tienes nombre" in texto_para_sistema().lower()
        assert "no inventes números" in texto_para_sistema().lower()
        yo = poner_nombre("Nilo")
        assert yo["nombre"] == "Nilo", yo
        assert "Me llamo Nilo" in presentacion()
        assert "Te llamas Nilo" in texto_para_sistema()
        yo = poner_nombre("Nilo II")
        assert yo["nombre"] == "Nilo II"
        assert yo["antes"]["nombre"] == "Nilo", yo
        yo = actualizar_yo({"esta_aprendiendo": "geometría"})
        assert yo["esta_aprendiendo"] == "geometría"
        assert yo["antes"]["esta_aprendiendo"] == (
            "a ser él mismo: su nombre y su identidad")
        print("  OK: identidad creada sin nombre, personas guardadas.")
        print("  OK: el nombre elegido se guarda y el viejo queda en 'antes'.")
        print("  OK: la presentación y el texto de sistema usan el nombre.")
        # Modo C: solo lo que Rubén marca.
        assert leer_modo_memoria() == "A+B", leer_modo_memoria()
        poner_modo_memoria("C")
        assert leer_modo_memoria() == "C"
        poner_modo_memoria("A+B")
        assert leer_modo_memoria() == "A+B"
        print("  OK: modo de memoria A+B por defecto, C se guarda y vuelve.")
    ARCHIVO_PERFIL = viejo_archivo


if __name__ == "__main__":
    _prueba()
