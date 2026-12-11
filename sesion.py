# Sesión en archivo — Pieza 1 del Frankenstein
# Idea copiada de dsh (ctx.sessions): un registro solo de añadido.
# Cada turno queda guardado, línea por línea, en sesion.jsonl,
# para poder revisar después qué preguntó Rubén, qué herramienta
# usó el bebé y qué respondió. Nunca se borra ni se reescribe
# lo ya guardado: solo se añade al final.
#
# Formato: un evento por línea, en JSON, con fecha, tipo y datos.
# Ejemplo de línea:
#   {"fecha": "2026-12-05T12:00:00", "tipo": "usuario", "texto": "¿cuánto es 5+7?"}
#   {"fecha": "...", "tipo": "herramienta", "nombre": "sumar", "argumentos": {"a": 5, "b": 7}, "resultado": 12}
#   {"fecha": "...", "tipo": "bebe", "texto": "Son 12."}
#
# Para usarlo desde el agente, solo hace falta:
#   from sesion import iniciar_sesion, guardar
#   iniciar_sesion()
#   guardar("usuario", texto=texto_usuario)
#   guardar("bebe", texto=respuesta)

import json
from datetime import datetime
from pathlib import Path

# El archivo vive junto al agente, en la carpeta Lira 2.0.
ARCHIVO_SESION = Path(__file__).with_name("sesion.jsonl")


def _ahora() -> str:
    """Fecha y hora local, en texto, para cada línea."""
    return datetime.now().isoformat(timespec="seconds")


def guardar(tipo: str, **datos) -> None:
    """Añade un evento al final de sesion.jsonl. Nunca borra nada."""
    evento = {"fecha": _ahora(), "tipo": tipo, **datos}
    with ARCHIVO_SESION.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(evento, ensure_ascii=False) + "\n")


def iniciar_sesion() -> None:
    """Marca el inicio de una sesión nueva, sin borrar las anteriores."""
    guardar("inicio_sesion", modelo="qwen3.5:4b")


def cerrar_sesion() -> None:
    """Marca el fin de la sesión, sin borrar nada."""
    guardar("fin_sesion")


def leer_sesion() -> list:
    """Lee todas las líneas guardadas, para revisarlas después.

    Si el archivo no existe todavía, devuelve una lista vacía.
    """
    if not ARCHIVO_SESION.exists():
        return []
    eventos = []
    with ARCHIVO_SESION.open(encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if linea:
                eventos.append(json.loads(linea))
    return eventos
