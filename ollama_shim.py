# Shim mínimo de `ollama` para probar el agente desde WSL — v3
# (2026-12-07; la v2 se perdió cuando la WSL se reinició y
# borró /tmp; esta copia vive en el proyecto para no perderla).
#
# La WSL (Python 3.14) no tiene la librería `ollama`; el
# agente la necesita para hablar con Ollama por Tailscale.
# Este módulo hace lo mismo por HTTP, con la interfaz que
# el agente usa:
#   ollama.chat(model, messages, tools=[funciones], think,
#               options) -> SimpleNamespace con .message
#     .message.content (str)
#     .message.tool_calls: lista de SimpleNamespace con
#       .function.name (str) y .function.arguments (dict)
#   Los mensajes pueden ser dicts o SimpleNamespace (el
#   agente reenvía respuesta_chat.message tal cual); al
#   serializarlos se vuelven dicts JSON.
#   Las funciones Python se convierten a esquemas de
#   herramienta con inspect.signature (a, b: int).
#
# Uso (en WSL2, en la carpeta Lira 2.0):
#   PYTHONPATH=/tmp/ollama_shim2 .venv-entrenar/bin/python \
#       agente_bebe.py prueba
#   (copiar este archivo a /tmp/ollama_shim2/ollama.py)
import inspect
import json
import urllib.request
from types import SimpleNamespace

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"


def _esquema_herramienta(funcion):
    """Una función Python -> esquema de herramienta Ollama."""
    firma = inspect.signature(funcion)
    propiedades = {}
    requeridos = []
    for nombre, parametro in firma.parameters.items():
        tipo = "integer" if parametro.annotation in (int, "int") \
            else "number"
        propiedades[nombre] = {"type": tipo}
        requeridos.append(nombre)
    return {
        "type": "function",
        "function": {
            "name": funcion.__name__,
            "description": (funcion.__doc__ or "").strip(),
            "parameters": {
                "type": "object",
                "properties": propiedades,
                "required": requeridos,
            },
        },
    }


def _mensaje_a_dict(mensaje):
    """Dict o SimpleNamespace -> dict JSON para Ollama."""
    if isinstance(mensaje, dict):
        return mensaje
    datos = {"role": getattr(mensaje, "role", "assistant"),
             "content": getattr(mensaje, "content", "") or ""}
    llamadas = getattr(mensaje, "tool_calls", None)
    if llamadas:
        datos["tool_calls"] = [
            {"function": {
                "name": llamada.function.name,
                "arguments": (llamada.function.arguments
                              if isinstance(
                                  llamada.function.arguments, dict)
                              else json.loads(
                                  llamada.function.arguments)),
            }}
            for llamada in llamadas
        ]
    return datos


def chat(model, messages, tools=None, think=False, options=None):
    """Como ollama.chat, por HTTP, sin la librería."""
    cuerpo = {
        "model": model,
        "messages": [_mensaje_a_dict(m) for m in messages],
        "stream": False,
        "think": bool(think),
    }
    if options:
        cuerpo["options"] = options
    if tools:
        cuerpo["tools"] = [_esquema_herramienta(f) for f in tools]
    peticion = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=300) as respuesta:
        datos = json.load(respuesta)
    mensaje = datos.get("message", {})
    llamadas = []
    for llamada in mensaje.get("tool_calls") or []:
        funcion = llamada.get("function", {})
        argumentos = funcion.get("arguments", {})
        if isinstance(argumentos, str):
            argumentos = json.loads(argumentos)
        llamadas.append(SimpleNamespace(
            function=SimpleNamespace(
                name=funcion.get("name", ""),
                arguments=argumentos)))
    return SimpleNamespace(message=SimpleNamespace(
        role=mensaje.get("role", "assistant"),
        content=mensaje.get("content", "") or "",
        tool_calls=llamadas))
