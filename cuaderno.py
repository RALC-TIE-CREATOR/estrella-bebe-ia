"""Pieza 12 — cuaderno de pasos (el plan del problema).

Por qué existe (2026-12-06, en vivo con Rubén): Estrella resolvió
bien los 3 primeros pasos de un problema de 4 (60, 42, 18), pero
luego repitió pasos y se inventó "60 veces 3", llegando a 45 en
vez de 15. Se perdió porque su memoria de trabajo, al compactar,
solo guarda la pregunta actual y la última respuesta: los pasos
que ya hizo se le borran.

El cuaderno es orden explícito, no memoria: un archivo
`pasos.json` donde anota cada paso que YA hizo, con su resultado
comprobado por la herramienta, y que NUNCA se poda en medio del
problema. Ampliar la memoria de trabajo sola no basta: el modelo
se pierde en medio de mucho texto aunque tenga contexto grande.
El cuaderno manda; la memoria de trabajo acompaña.

Reglas:
- Cada paso anotado trae su valor calculado por Python, no lo que
  el modelo cree que dio. Un paso repetido con el mismo texto y
  el mismo valor NO se anota dos veces: así no se repite.
- El cuaderno pertenece a UNA pregunta. Una pregunta nueva abre
  un cuaderno nuevo; "sigue" sigue en el mismo.
- Al terminar el problema, el cuaderno se cierra con el resultado
  final, y queda guardado como testigo, no se borra.
- No llama al modelo: anotar y leer son Python, no gastan tokens.
"""
import json
import os
from datetime import datetime

CARPETA = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_CUADERNO = os.path.join(CARPETA, "pasos.json")


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _leer() -> dict:
    if not os.path.exists(ARCHIVO_CUADERNO):
        return {"pregunta": None, "pasos": [], "resultado_final": None}
    with open(ARCHIVO_CUADERNO, encoding="utf-8") as f:
        return json.load(f)


def _escribir(cuaderno: dict) -> None:
    with open(ARCHIVO_CUADERNO, "w", encoding="utf-8") as f:
        json.dump(cuaderno, f, ensure_ascii=False, indent=2)


def nuevo_cuaderno() -> dict:
    """Cuaderno vacío: empieza una charla limpia, sin pasos de
    otra charla. Un cuaderno viejo no contamina un problema
    nuevo, aunque la pregunta sea la misma."""
    cuaderno = {"pregunta": None, "pasos": [],
                "resultado_final": None, "fecha": _ahora()}
    _escribir(cuaderno)
    return cuaderno


def valor_de_paso(texto: str):
    """El valor ya anotado de un paso, o None si no está."""
    for paso in _leer().get("pasos", []):
        if paso["texto"] == texto:
            return paso["valor"]
    return None


def abrir_cuaderno(pregunta: str) -> dict:
    """Abre el cuaderno para una pregunta. Si es la misma pregunta
    que ya tenía Y el cuaderno sigue abierto (sin resultado
    final), sigue en ese cuaderno; si es nueva, empieza uno
    nuevo (el viejo queda cerrado como testigo en el archivo,
    con su último valor). Si el cuaderno viejo ya está cerrado,
    se empieza uno nuevo aunque la pregunta sea la misma: un
    problema terminado no se reanuda, se vuelve a hacer."""
    cuaderno = _leer()
    if (cuaderno.get("pregunta") == pregunta
            and cuaderno.get("resultado_final") is None):
        return cuaderno
    if cuaderno.get("pasos"):
        cerrar_cuaderno(cuaderno["pasos"][-1]["valor"])
    cuaderno = {"pregunta": pregunta, "pasos": [],
                "resultado_final": None, "fecha": _ahora()}
    _escribir(cuaderno)
    return cuaderno


def anotar_paso(texto: str, valor) -> dict:
    """Anota un paso YA hecho, con su valor comprobado.

    Si ese mismo paso (mismo texto, mismo valor) ya está anotado,
    no se duplica: devuelve el cuaderno tal cual y marca
    "repetido": True. Así el bebé no repite pasos.
    """
    cuaderno = _leer()
    for paso in cuaderno["pasos"]:
        if paso["texto"] == texto and str(paso["valor"]) == str(valor):
            return {"cuaderno": cuaderno, "repetido": True}
    cuaderno["pasos"].append({
        "n": len(cuaderno["pasos"]) + 1,
        "texto": texto,
        "valor": valor,
        "fecha": _ahora(),
    })
    _escribir(cuaderno)
    return {"cuaderno": cuaderno, "repetido": False}


def ya_hecho(texto: str) -> bool:
    """True si ese paso ya está anotado en el cuaderno."""
    return any(p["texto"] == texto for p in _leer()["pasos"])


def cerrar_cuaderno(resultado_final) -> dict:
    """Cierra el problema con su resultado final. El cuaderno
    queda guardado como testigo; abrir otro problema lo reemplaza."""
    cuaderno = _leer()
    cuaderno["resultado_final"] = resultado_final
    cuaderno["fecha_cierre"] = _ahora()
    _escribir(cuaderno)
    return cuaderno


def texto_estado() -> str:
    """Lo que el agente pone en el sistema: los pasos ya hechos,
    para que el modelo no los repita ni se invente otros."""
    cuaderno = _leer()
    if not cuaderno.get("pasos"):
        return ""
    hechos = ", ".join(f"{p['texto']}={p['valor']}"
                       for p in cuaderno["pasos"])
    ultimo = cuaderno["pasos"][-1]
    texto = (f"Cuaderno de pasos del problema actual "
             f"({cuaderno.get('pregunta', '')}): ya hiciste {hechos}. "
             f"El ÚLTIMO valor que tienes es {ultimo['valor']} "
             f"(de {ultimo['texto']}). El siguiente paso usa ESE "
             f"valor, no otro número de la charla. No repitas esos "
             f"pasos ni inventes otros.")
    if cuaderno.get("resultado_final") is not None:
        texto += (f" El resultado final ya es "
                  f"{cuaderno['resultado_final']}.")
    return texto


def _prueba() -> None:
    """Auto-prueba en carpeta temporal, sin tocar Lira 2.0."""
    import tempfile
    global ARCHIVO_CUADERNO
    viejo = ARCHIVO_CUADERNO
    with tempfile.TemporaryDirectory() as tmp:
        ARCHIVO_CUADERNO = os.path.join(tmp, "pasos.json")
        abrir_cuaderno("María: 5x12, -18, +2x9, /4")
        assert texto_estado() == ""
        r = anotar_paso("5x12", 60)
        assert not r["repetido"]
        r = anotar_paso("60-18", 42)
        assert not r["repetido"]
        # El mismo paso no se duplica: así no se repite.
        r = anotar_paso("60-18", 42)
        assert r["repetido"] and len(r["cuaderno"]["pasos"]) == 2
        assert ya_hecho("5x12") and not ya_hecho("60/4")
        estado = texto_estado()
        assert "5x12=60" in estado and "60-18=42" in estado
        assert "ÚLTIMO valor que tienes es 42" in estado
        cerrar_cuaderno(15)
        assert "resultado final ya es 15" in texto_estado().lower()
        # Pregunta nueva, cuaderno nuevo.
        abrir_cuaderno("otra pregunta")
        assert _leer()["pasos"] == []
        print("  OK: los pasos se anotan con valor comprobado.")
        print("  OK: un paso repetido no se duplica.")
        print("  OK: el estado del cuaderno se lee para el sistema.")
        print("Prueba superada: el cuaderno no se pierde ni se repite.")
    ARCHIVO_CUADERNO = viejo


if __name__ == "__main__":
    _prueba()
