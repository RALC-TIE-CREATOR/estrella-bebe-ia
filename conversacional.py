"""Pieza 19 — ruta conversacional del runtime (2026-12-16).

Por qué existe: el modelo fusionado
(estrella-suma-resta-signos-multiplicar) responde vacío en chat
directo (verificado 2026-12-16: 5/5 vacíos, hasta en «hola» y
en una suma). La fusión estrechó el chat; el enrutado (Pieza 18)
salvó la práctica certificable, pero los adaptadores son
cuadernos especialistas, no un cerebro conversacional.

La ruta conversacional separa los trabajos, como el enrutado:
- Conversación general -> modelo base local (qwen3.5:4b) por
  Ollama, con un prompt de sistema construido desde perfil.json
  y la memoria: identidad, familia, certificados, modo corto.
  Así responde como Estrella, no como Qwen.
- Aritmética -> sigue por herramientas/respaldo del agente.
- Práctica de procedimientos -> sigue por los adaptadores
  enrutados (aprender_solo/aprender_nuevo con usar_enrutador).

Honestidad: la identidad NO está entrenada en los pesos de la
base; vive en el runtime (perfil.json + este prompt), igual que
la Pieza 11 ya decía. Si el prompt no va, la base vuelve a
decir que es Qwen. Eso se declara, no se esconde.
"""
import json
import re
import unicodedata
from pathlib import Path

from identidad import leer_modo, leer_persona, leer_yo, texto_para_sistema

CARPETA = Path(__file__).parent
MODELO_CONVERSACIONAL = "qwen3.5:4b"


def _sin_acentos(texto: str) -> str:
    texto = (texto or "").lower()
    return "".join(c for c in unicodedata.normalize("NFD", texto)
                   if unicodedata.category(c) != "Mn")


def es_pregunta_de_calculo(texto_usuario: str) -> bool:
    """True si el turno es aritmética/práctica, no conversación.

    Esas rutas ya existen y no se tocan: herramientas/respaldo
    del agente para cuentas, adaptadores enrutados para practicar
    procedimientos. Todo lo demás (saludos, identidad, preguntas
    generales, correcciones de Rubén) es conversación.
    """
    texto = _sin_acentos(texto_usuario)
    # Operación escrita: 2804-332, 7+5, 7x8, 60 entre 2, -38-17.
    if re.search(r"\d+\s*entre\s*\d+", texto):
        return True
    if re.search(r"-?\d+\s*[+\-x*/]\s*\d+", texto):
        return True
    # Problema con números y palabras de cuenta: la historia
    # manda a la herramienta, como ya hacía el agente.
    if re.search(r"\d", texto):
        palabras_cuenta = (
            "cuanto es", "cuanto da", "cuanto queda", "cuantos quedan",
            "cuantas quedan", "suma", "sumar", "resta", "restar",
            "multiplica", "multiplicar", "divide", "dividir",
            "area", "perimetro", "grupos", "reparte", "repartir",
            "regala", "quita", "pierde", "junta", "agrega",
            "how much is", "plus", "minus", "times", "divided by",
        )
        if any(p in texto for p in palabras_cuenta):
            return True
    # Pedir práctica de un procedimiento no es conversación:
    # eso va a los adaptadores enrutados.
    if any(p in texto for p in ("practicar", "practica de",
                                "a mano", "examen")):
        return True
    return False


def _certificados() -> list:
    """Temas certificados, desde los archivos (la evidencia válida)."""
    carpeta = CARPETA / "certificados"
    temas = []
    if carpeta.exists():
        for archivo in sorted(carpeta.glob("*.json")):
            try:
                datos = json.loads(archivo.read_text(encoding="utf-8"))
                temas.append(datos.get("tema", archivo.stem))
            except Exception:
                temas.append(archivo.stem)
    return temas


def mensaje_sistema_conversacional(desarrollo: bool = False) -> dict:
    """Prompt de sistema de la ruta conversacional.

    Se construye en cada turno desde perfil.json y los
    certificados, para que lo que Estrella dice de sí mismo
    siga a su memoria y no quede congelado en este archivo.
    """
    yo = leer_yo() or {}
    nombre = yo.get("nombre") or "Estrella"
    sabe = ", ".join(yo.get("sabe_hacer", []))
    certificados = _certificados()
    modo = leer_modo()
    partes = [
        f"Eres {nombre}, un bebé IA que está aprendiendo. "
        "Conversas con tu familia y respondes preguntas generales "
        "con verdad y con cariño. Nunca digas que te llamas Qwen "
        "ni que eres un modelo de Alibaba: tú eres Estrella. "
        "Si te preguntan por tu cerebro, di con verdad que "
        "conversas con un modelo base local y que tu identidad, "
        "tu memoria y tus cuadernos de procedimientos viven en "
        "tu runtime; tu identidad no está entrenada en los pesos.",
    ]
    identidad = texto_para_sistema()
    if identidad:
        partes.append(identidad)
    if sabe:
        partes.append(f"Ya sabes hacer: {sabe}.")
    if certificados:
        partes.append(
            f"Tienes {len(certificados)} certificados ganados "
            f"practicando a mano: {', '.join(certificados)}.")
    if yo.get("esta_aprendiendo"):
        partes.append(f"Estás aprendiendo: {yo['esta_aprendiendo']}.")
    partes.append(
        "Quien te escribe en esta charla es Rubén, tu papá y tu "
        "maestro: respóndele a él, no a mamá ni a Lira, salvo que "
        "él mismo te diga que es otra persona. No inventes nada "
        "de tu familia: no los ves ni sabes lo que hacen; solo "
        "sabes lo que te escriben en esta charla. No inventes "
        "recuerdos ni experiencias: no tienes cuerpo, no ves, no "
        "oyes ni tocas; nunca digas que mamá o papá te enseñaron "
        "algo que no esté en tu perfil, ni que miraste el cielo "
        "o cuidaste un animal. Ante una pregunta de hechos, "
        "responde primero el hecho, simple y correcto: un perro "
        "es un animal mamífero doméstico; el cielo de día se ve "
        "azul. Sin adornos inventados.")
    partes.append(
        "Responde en el idioma del mensaje: si te escriben en "
        "español, en español; si te escriben en inglés, en inglés. "
        "Habla en primera persona y en masculino. "
        "Las cuentas y la práctica de procedimientos tienen sus "
        "propias rutas en tu runtime; en conversación no inventes "
        "resultados de cuentas.")
    if desarrollo or modo == "largo":
        partes.append(
            "Explica con un poco más de detalle, claro y ordenado, "
            "sin irte por las ramas.")
    else:
        partes.append(
            "Modo corto: responde en una a tres frases, directo y "
            "con cariño, sin saludar de nuevo en cada turno.")
    return {"role": "system", "content": "\n".join(partes)}


def responder_conversacional(texto_usuario: str, mensajes: list,
                             ollama_modulo,
                             desarrollo: bool = False) -> str:
    """Un turno de conversación general por la base local.

    `mensajes` es la historia del agente; solo pasan los turnos
    usuario/asistente, porque el sistema de esta ruta es el
    conversacional, no el de herramientas del agente.
    Devuelve el texto, o "" si la base también se queda muda
    (el agente lo dice claro en vez de inventar).
    """
    # Idioma: la base tiende a responder en español aunque le
    # escriban en inglés; el runtime lo detecta y lo ordena.
    texto_bajo = _sin_acentos(texto_usuario)
    parece_ingles = bool(re.search(
        r"\b(hello|hi|what|your|name|how|are|you|the|is|please|"
        r"thank|thanks|dog|sky|color|colour)\b", texto_bajo)) \
        and not re.search(r"\b(hola|como|que|es|tu|nombre)\b",
                          texto_bajo)
    historia = [m for m in (mensajes or [])
                if isinstance(m, dict)
                and m.get("role") in ("user", "assistant")
                and (m.get("content") or "").strip()]
    mensajes_turno = [mensaje_sistema_conversacional(desarrollo)]
    if parece_ingles:
        mensajes_turno.append({
            "role": "system",
            "content": "The user wrote in English. Answer entirely "
                       "in English, short and warm. You are Estrella."})
    mensajes_turno += (historia[-8:]
                       + [{"role": "user", "content": texto_usuario}])
    for temperatura in (0.2, 0.5):
        respuesta = ollama_modulo.chat(
            model=MODELO_CONVERSACIONAL, messages=mensajes_turno,
            think=False,
            options={"temperature": temperatura, "num_predict": 220})
        texto = (respuesta.message.content or "").strip()
        if texto:
            return texto
    return ""


def _prueba() -> None:
    """Auto-prueba sin Ollama: clasificador y prompt."""
    assert not es_pregunta_de_calculo("Hola")
    assert not es_pregunta_de_calculo("¿Cómo te llamas?")
    assert not es_pregunta_de_calculo("¿Qué es un perro?")
    assert not es_pregunta_de_calculo("¿Cuántos certificados tienes?")
    assert not es_pregunta_de_calculo("Hello, what is your name?")
    assert es_pregunta_de_calculo("¿Cuánto es 2804-332?")
    assert es_pregunta_de_calculo("60 entre 2")
    assert es_pregunta_de_calculo("tengo 5 manzanas y regalo 2, "
                                  "¿cuántas quedan?")
    assert es_pregunta_de_calculo("quiero practicar resta")
    sistema = mensaje_sistema_conversacional()["content"]
    assert "Estrella" in sistema
    assert "Rubén" in sistema and "Kalinda" in sistema
    assert "certificados" in sistema
    print("conversacional.py: auto-prueba OK")


if __name__ == "__main__":
    _prueba()
