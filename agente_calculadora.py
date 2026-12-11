# Agente con calculadora - Bebé IA (paso 1)
# Modelo: qwen3.5:4b en Ollama, en local, modo rápido (think=False)
# Idea: el bebé no adivina la suma, usa la herramienta calculadora.
# Para correrlo, en PowerShell, dentro de la carpeta Lira 2.0:
#   python agente_calculadora.py
# Si da error de que no encuentra ollama, usa el Python 3.11:
#   py -3.11 agente_calculadora.py
# Para salir, escribe: salir

import ollama

MODELO = "qwen3.5:4b"


def sumar(a: int, b: int) -> int:
    """
    Suma dos números enteros.

    Args:
        a: El primer número.
        b: El segundo número.
    Returns:
        int: La suma de a + b.
    """
    return a + b


def restar(a: int, b: int) -> int:
    """
    Resta dos números enteros.

    Args:
        a: El número del que se resta.
        b: El número que se resta.
    Returns:
        int: La resta de a - b.
    """
    return a - b


# Las herramientas que el bebé puede usar.
HERRAMIENTAS = [sumar, restar]
FUNCIONES = {
    "sumar": sumar,
    "restar": restar,
}

MENSAJE_SISTEMA = {
    "role": "system",
    "content": (
        "Eres un bebé IA que está aprendiendo a sumar y restar. "
        "Cuando te pidan sumar o restar, usa SIEMPRE la herramienta "
        "calculadora (sumar o restar), no adivines el resultado. "
        "Responde en español, corto y con cariño."
    ),
}


def preguntar_al_bebe(texto_usuario: str) -> str:
    """Un turno: pregunta al modelo, usa la calculadora si la pide, responde."""
    mensajes = [MENSAJE_SISTEMA, {"role": "user", "content": texto_usuario}]

    respuesta = ollama.chat(
        model=MODELO,
        messages=mensajes,
        tools=HERRAMIENTAS,
        think=False,  # modo rápido, sin pensar 8 segundos
    )

    # Si el modelo pidió usar una herramienta, la ejecutamos en Python.
    if respuesta.message.tool_calls:
        mensajes.append(respuesta.message)
        for llamada in respuesta.message.tool_calls:
            nombre = llamada.function.name
            argumentos = llamada.function.arguments
            funcion = FUNCIONES.get(nombre)
            if funcion is None:
                resultado = f"No conozco la herramienta {nombre}"
            else:
                valor = funcion(**argumentos)
                resultado = str(valor)
                print(f"Usando calculadora: {nombre}({argumentos}) = {resultado}")
            mensajes.append({"role": "tool", "content": resultado})

        # Con el resultado de la calculadora, el modelo da la respuesta final.
        final = ollama.chat(
            model=MODELO,
            messages=mensajes,
            think=False,
        )
        return final.message.content or ""

    return respuesta.message.content or ""


def main() -> None:
    print("Bebé IA con calculadora (qwen3.5:4b, modo rápido)")
    print("Escríbeme algo como: ¿cuánto es 2 + 3?  o  ¿cuánto es 10 - 4?")
    print("Para salir, escribe: salir")
    print()
    while True:
        try:
            texto = input("Tú: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n¡Hasta luego!")
            break
        if texto.lower() in ("salir", "exit", "bye", "adios", "adiós"):
            print("Bebé: ¡Hasta luego!")
            break
        if not texto:
            continue
        try:
            respuesta = preguntar_al_bebe(texto)
        except Exception as error:  # noqa: BLE001 - mensaje claro para Rubén
            print(f"Bebé: No pude hablar con Ollama. Revisa que Ollama esté corriendo. Error: {error}")
            continue
        print(f"Bebé: {respuesta}")


if __name__ == "__main__":
    main()
