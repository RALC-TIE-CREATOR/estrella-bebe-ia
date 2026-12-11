# Memoria del bebé IA — 5 niveles (diseño en niveles-de-memoria-diseno.md)
# Pieza 2 del Frankenstein, después de la sesión en archivo.
# Cada nivel vive en su propio archivo, junto al agente, en la
# carpeta Lira 2.0. Nada se borra a ciegas: la episódica solo se
# poda vía consolidación, las reglas solo se corrigen, y
# sesion.jsonl nunca se toca desde aquí.
#
# Archivos:
#   episodios.jsonl     — nivel 2, solo lo que enseñó algo, una línea por episodio
#   reglas.json         — nivel 3, reglas probadas, lista en JSON
#   procedimientos.json — nivel 4, el procedimiento escrito en pasos
#   perfil.json         — nivel 5, una ficha por persona (empieza Rubén)
#
# Nivel 1 (trabajo) no vive en archivo: es la lista `mensajes`
# del agente mientras corre, y se borra al salir.
# Nivel 4 en pesos vive en el LoRA, no aquí: aquí solo vive el
# procedimiento escrito, para explicarlo cuando lo pidan.
#
# Decisión pendiente (ver el diseño, sección 6): qué cuenta como
# "me enseñó algo". Por defecto, este módulo NO decide por el bebé:
# guardar_episodio() guarda lo que le pasen, y es el juicio el que
# decide qué pasa. Así no se guarda ruido por accidente.

import json
from datetime import datetime
from pathlib import Path

CARPETA = Path(__file__).parent
ARCHIVO_EPISODIOS = CARPETA / "episodios.jsonl"
ARCHIVO_REGLAS = CARPETA / "reglas.json"
ARCHIVO_PROCEDIMIENTOS = CARPETA / "procedimientos.json"
ARCHIVO_PERFIL = CARPETA / "perfil.json"


def _ahora() -> str:
    """Fecha y hora local, en texto."""
    return datetime.now().isoformat(timespec="seconds")


def _leer_lista_json(ruta: Path) -> list:
    """Lee una lista en JSON; si el archivo no existe, devuelve []."""
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)
    return datos if isinstance(datos, list) else []


def _leer_diccionario_json(ruta: Path) -> dict:
    """Lee un diccionario en JSON; si no existe, devuelve {}."""
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)
    return datos if isinstance(datos, dict) else {}


def _escribir_json(ruta: Path, datos) -> None:
    """Escribe datos en JSON, con tildes, sin borrar nada más."""
    with ruta.open("w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")


# ---- Nivel 2: episódica ----

def guardar_episodio(episodio: dict) -> dict:
    """Añade un episodio a episodios.jsonl. Solo se añade, nunca borra.

    Un episodio es: fecha, objetivo, pregunta, qué hizo el bebé,
    qué salió bien o mal, y qué enseñó. Ejemplo:
      {"objetivo": "sumar y restar", "pregunta": "587965482-5487931875",
       "resultado": -4899966393, "que_enseno":
       "restar un número mayor de uno menor da negativo, y no es un error"}
    """
    episodio = {"fecha": _ahora(), **episodio}
    with ARCHIVO_EPISODIOS.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(episodio, ensure_ascii=False) + "\n")
    return episodio


def leer_episodios() -> list:
    """Lee todos los episodios guardados. Si no hay archivo, []."""
    if not ARCHIVO_EPISODIOS.exists():
        return []
    episodios = []
    with ARCHIVO_EPISODIOS.open(encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if linea:
                episodios.append(json.loads(linea))
    return episodios


# ---- Nivel 3: semántica ----

def guardar_regla(regla: str, ejemplos=None) -> dict:
    """Añade una regla probada a reglas.json. Solo desde consolidación.

    Las reglas no se borran, solo se corrigen (ver corregir_regla).
    Cada regla lleva número, fecha, ejemplos, usos y fallos.
    """
    reglas = _leer_lista_json(ARCHIVO_REGLAS)
    nueva = {
        "numero": len(reglas) + 1,
        "regla": regla,
        "ejemplos": ejemplos or [],
        "fecha": _ahora(),
        "usos": 0,
        "fallos": 0,
    }
    reglas.append(nueva)
    _escribir_json(ARCHIVO_REGLAS, reglas)
    return nueva


def leer_reglas() -> list:
    """Lee todas las reglas probadas."""
    return _leer_lista_json(ARCHIVO_REGLAS)


def reglas_para_sistema() -> str:
    """Las reglas en texto corto, para inyectarlas en el mensaje de sistema."""
    reglas = leer_reglas()
    if not reglas:
        return ""
    lineas = ["Reglas que ya aprendiste:"]
    for regla in reglas:
        lineas.append(f"- {regla['regla']}")
    return "\n".join(lineas)


def corregir_regla(numero: int, regla_nueva: str) -> bool:
    """Corrige una regla que falló. No la borra, la tacha y la reemplaza.

    Devuelve True si la encontró, False si no existe ese número.
    """
    reglas = _leer_lista_json(ARCHIVO_REGLAS)
    for regla in reglas:
        if regla.get("numero") == numero:
            regla["regla_anterior"] = regla["regla"]
            regla["regla"] = regla_nueva
            regla["fecha_correccion"] = _ahora()
            _escribir_json(ARCHIVO_REGLAS, reglas)
            return True
    return False


# ---- Nivel 4: procedimental (escrito, no en pesos) ----

def guardar_procedimiento(nombre: str, pasos: list) -> dict:
    """Guarda el procedimiento escrito en procedimientos.json.

    El cambio en los pesos vive en el LoRA, no aquí. Aquí vive el
    texto en pasos, para que el bebé explique cómo lo hizo.
    """
    procedimientos = _leer_diccionario_json(ARCHIVO_PROCEDIMIENTOS)
    procedimientos[nombre] = {"pasos": pasos, "fecha": _ahora()}
    _escribir_json(ARCHIVO_PROCEDIMIENTOS, procedimientos)
    return procedimientos[nombre]


def leer_procedimiento(nombre: str):
    """Lee un procedimiento por nombre. None si no existe."""
    procedimientos = _leer_diccionario_json(ARCHIVO_PROCEDIMIENTOS)
    return procedimientos.get(nombre)


# ---- Nivel 5: relacional ----

def actualizar_perfil(persona: str, datos: dict) -> dict:
    """Actualiza la ficha de una persona en perfil.json. No la borra.

    Si un dato cambia, el valor viejo queda guardado como
    "antes_le_gustaba" / en el historial, con fecha.
    """
    perfil = _leer_diccionario_json(ARCHIVO_PERFIL)
    ficha = perfil.get(persona, {"nombre": persona, "fecha": _ahora()})
    for clave, valor in datos.items():
        if clave in ficha and ficha[clave] != valor:
            ficha.setdefault("antes", {})[clave] = ficha[clave]
        ficha[clave] = valor
    ficha["ultima_actualizacion"] = _ahora()
    perfil[persona] = ficha
    _escribir_json(ARCHIVO_PERFIL, perfil)
    return ficha


def leer_perfil(persona: str):
    """Lee la ficha de una persona. None si no existe."""
    perfil = _leer_diccionario_json(ARCHIVO_PERFIL)
    return perfil.get(persona)


# ---- Leer toda la memoria al empezar ----

def leer_memoria() -> dict:
    """Lee reglas, perfil, episodios y procedimientos al empezar.

    Es lo que el agente carga antes de preguntar al modelo.
    """
    return {
        "reglas": leer_reglas(),
        "reglas_texto": reglas_para_sistema(),
        "episodios": leer_episodios(),
        "perfil": _leer_diccionario_json(ARCHIVO_PERFIL),
        "procedimientos": _leer_diccionario_json(ARCHIVO_PROCEDIMIENTOS),
    }


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin tocar Lira 2.0.

    Con el episodio del negativo grande: verifica que guarda
    1 episodio, 1 regla con ejemplos, el procedimiento de sumar,
    y la ficha de Rubén; que corregir una regla guarda la
    anterior, no la borra; y que leer_memoria() lo lee todo.
    """
    import tempfile

    print("Prueba de memoria.py (en carpeta temporal)...")
    global ARCHIVO_EPISODIOS, ARCHIVO_REGLAS
    global ARCHIVO_PROCEDIMIENTOS, ARCHIVO_PERFIL
    originales = (ARCHIVO_EPISODIOS, ARCHIVO_REGLAS,
                  ARCHIVO_PROCEDIMIENTOS, ARCHIVO_PERFIL)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            ARCHIVO_EPISODIOS = base / "episodios.jsonl"
            ARCHIVO_REGLAS = base / "reglas.json"
            ARCHIVO_PROCEDIMIENTOS = base / "procedimientos.json"
            ARCHIVO_PERFIL = base / "perfil.json"

            # 1. Episodio: el negativo grande.
            guardar_episodio({
                "objetivo": "sumar y restar",
                "pregunta": "587965482-5487931875",
                "resultado": -4899966393,
                "que_enseno": "Restar un número mayor de uno menor "
                              "da un resultado negativo, y no es un error.",
            })
            assert len(leer_episodios()) == 1, leer_episodios()
            print("  OK: 1 episodio guardado en episodios.jsonl.")

            # 2. Regla con ejemplos.
            regla = guardar_regla(
                "Restar un número mayor de uno menor da un resultado "
                "negativo, y no es un error.",
                ejemplos=["587965482-5487931875"])
            assert regla["numero"] == 1, regla
            assert len(leer_reglas()) == 1
            print("  OK: 1 regla guardada en reglas.json, con ejemplos.")

            # 3. Corregir una regla guarda la anterior, no la borra.
            assert corregir_regla(1, "Restar un número mayor da negativo.") \
                is True
            corregida = leer_reglas()[0]
            assert corregida["regla_anterior"] != "", corregida
            print("  OK: corregir una regla guarda la anterior.")

            # 4. Procedimiento escrito.
            guardar_procedimiento("suma", ["Suma las unidades.",
                                           "Suma las decenas, con llevada."])
            assert leer_procedimiento("suma") is not None
            print("  OK: procedimiento guardado en procedimientos.json.")

            # 5. Ficha de Rubén, y cambio de gusto guarda lo anterior.
            actualizar_perfil("Rubén", {"le_gusta": "que el bebé use "
                                        "la calculadora y no adivine"})
            actualizar_perfil("Rubén", {"le_gusta": "que le expliquen "
                                        "despacio"})
            ficha = leer_perfil("Rubén")
            assert ficha["antes"]["le_gusta"] != "", ficha
            print("  OK: ficha de Rubén en perfil.json, con lo anterior guardado.")

            # 6. Leer toda la memoria al empezar.
            memoria = leer_memoria()
            assert len(memoria["reglas"]) == 1
            assert len(memoria["episodios"]) == 1
            assert "Rubén" in memoria["perfil"]
            print("  OK: leer_memoria() lee reglas, episodios y perfil.")
    finally:
        (ARCHIVO_EPISODIOS, ARCHIVO_REGLAS,
         ARCHIVO_PROCEDIMIENTOS, ARCHIVO_PERFIL) = originales

    print("Prueba superada: la memoria guarda en 5 niveles, sin borrar.")


if __name__ == "__main__":
    _prueba()
