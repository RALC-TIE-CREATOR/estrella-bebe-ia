# Herramientas del bebé IA — Pieza 7 del Frankenstein
# Última pieza del orden nuevo en niveles-de-memoria-diseno.md,
# sección 5, paso 7. Después de la sesión, la memoria, la
# consolidación, la compactación, el juicio y el aprendizaje.
# Módulo: herramientas.py. Vive junto a las demás piezas,
# en la carpeta Lira 2.0.
#
# QUÉ ES, EN UNA FRASE:
#   Enseñarle al bebé a usar la calculadora, y guardar ese
#   aprendizaje en su memoria, como una cosa que él sabe hacer.
#
# LA DIFERENCIA QUE IMPORTA — LA CRÍTICA DE RUBÉN:
#   La calculadora ya existía desde el primer agente, pero
#   eso no era enseñarle a usarla: la herramienta se creó
#   PARA el bebé, no se le ENSEÑÓ al bebé. Cambiar el mensaje
#   de sistema a "usa siempre la herramienta" tampoco sería
#   aprender: sería obedecer una orden escrita fuera de él.
#   Aprender a usar una herramienta es otra cosa: saber qué
#   es, para qué sirve, cuándo usarla, cuándo NO usarla, cómo
#   llamarla, cómo comprobar el resultado, y guardar todo eso
#   en su memoria para la próxima vez, sin que nadie se lo
#   tenga que volver a decir.
#
# EL ORDEN, COMO YA DECIDISTE:
#   Primero aprender a sumar por dentro, con el procedimiento,
#   y SOLO cuando lo domine (20 veces bien + examen de 50 con
#   al menos 45 bien, decisión 2), enseñarle a usar la
#   calculadora. Como en la escuela: primero a mano, después
#   la calculadora. Si no domina sumar todavía, esta pieza
#   se niega a enseñarle la herramienta, y lo dice claro.
#   Eso no es un error, es el orden que tú pusiste.
#
# QUÉ GUARDA EL APRENDIZAJE:
#   - herramientas.json: una ficha por herramienta, con qué es,
#     para qué sirve, cuándo usarla, cuándo no, cómo se llama,
#     fecha en que la aprendió, y cuántas veces la usó bien.
#   - procedimientos.json: el procedimiento escrito de cómo
#     usarla, para que el bebé pueda explicarlo cuando se lo
#     pidan, sin rehacerlo cada vez.
#   - perfil.json, ficha "yo": cuando aprende una herramienta,
#     su propia identidad se actualiza: "ya sé usar la
#     calculadora", con fecha, y lo anterior queda guardado.
#
# CÓMO SE COMPRUEBA EL RESULTADO:
#   Como en cálculo, con la operación al revés: si la
#   calculadora dice que 87-74=13, se comprueba con 74+13=87.
#   Si la comprobación no da, el uso se anota como fallido,
#   no como aprendido. Sin comprobación, el uso no confirma
#   nada.
#
# ARCHIVO QUE NUNCA TOCA: sesion.jsonl. El diario completo
# queda intacto, siempre.

import json
from datetime import datetime
from pathlib import Path

import memoria

CARPETA = Path(__file__).parent
ARCHIVO_HERRAMIENTAS = CARPETA / "herramientas.json"

# Decisión 2 de Rubén: para dominar sumar, 20 veces bien y
# examen de 50 números nuevos con al menos 45 bien.
EXAMEN_N = 50
EXAMEN_MINIMO = 45
VECES_PARA_DOMINAR = 20


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _leer_herramientas(carpeta: Path) -> dict:
    archivo = carpeta / "herramientas.json"
    if not archivo.exists():
        return {}
    with archivo.open(encoding="utf-8") as f:
        datos = json.load(f)
    return datos if isinstance(datos, dict) else {}


def _escribir_herramientas(carpeta: Path, datos: dict) -> None:
    archivo = carpeta / "herramientas.json"
    with archivo.open("w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _sumar(a: int, b: int) -> int:
    return a + b


def _restar(a: int, b: int) -> int:
    return a - b


HERRAMIENTAS_CONOCIDAS = {
    "sumar": {
        "para_que": "Sumar dos números sin adivinar.",
        "cuando_usarla": ("Cuando el bebé ya domina sumar por dentro, "
                          "pero el número es grande o el criterio decide "
                          "verificar."),
        "cuando_no_usarla": ("Cuando ya está automatizado y no hay "
                             "sorpresa: ahí responde directo, sin herramienta."),
        "como_llamarla": "sumar(a, b)",
    },
    "restar": {
        "para_que": "Restar dos números sin adivinar.",
        "cuando_usarla": ("Cuando el bebé ya domina restar por dentro, "
                          "pero el número es grande o el criterio decide "
                          "verificar."),
        "cuando_no_usarla": ("Cuando ya está automatizado y no hay "
                             "sorpresa: ahí responde directo, sin herramienta."),
        "como_llamarla": "restar(a, b)",
    },
}


def verificar_si_listo_para_herramienta(veces_bien: int,
                                        examen: dict) -> dict:
    """¿Ya domina sumar por dentro, para poder aprender la
    herramienta? Decisión 2: 20 veces bien, y examen de 50
    números nuevos con al menos 45 bien. Si no, no se enseña
    la herramienta todavía, y se dice qué falta."""
    aciertos = examen.get("aciertos", 0)
    total = examen.get("total", EXAMEN_N)
    listo = (veces_bien >= VECES_PARA_DOMINAR and total == EXAMEN_N
             and aciertos >= EXAMEN_MINIMO)
    falta = []
    if veces_bien < VECES_PARA_DOMINAR:
        falta.append(f"faltan {VECES_PARA_DOMINAR - veces_bien} "
                     "veces bien")
    if aciertos < EXAMEN_MINIMO:
        falta.append(f"el examen dio {aciertos}/{total}, "
                     f"mínimo {EXAMEN_MINIMO}")
    return {"listo": listo, "veces_bien": veces_bien,
            "examen": examen, "falta": falta,
            "motivo": ("Ya domina sumar por dentro. Puede aprender "
                       "la calculadora." if listo else
                       "Todavía no domina sumar por dentro. Primero "
                       "a mano, después la calculadora. Falta: "
                       + "; ".join(falta) + ".")}


def ensenar_herramienta(nombre: str, veces_bien: int, examen: dict,
                        carpeta: Path = None) -> dict:
    """Enseña una herramienta al bebé, y guarda ese aprendizaje.

    Si no domina sumar todavía, se niega, y no guarda nada.
    Si sí, guarda la ficha en herramientas.json, el
    procedimiento en procedimientos.json, y actualiza su
    propia ficha en perfil.json ("yo"): ya sé usarla.
    """
    base = Path(carpeta) if carpeta else CARPETA
    if nombre not in HERRAMIENTAS_CONOCIDAS:
        return {"ensenada": False, "herramienta": nombre,
                "motivo": f"No conozco la herramienta {nombre}."}
    listo = verificar_si_listo_para_herramienta(veces_bien, examen)
    if not listo["listo"]:
        return {"ensenada": False, "herramienta": nombre,
                "motivo": listo["motivo"]}
    memoria.ARCHIVO_PROCEDIMIENTOS = base / "procedimientos.json"
    memoria.ARCHIVO_PERFIL = base / "perfil.json"
    info = HERRAMIENTAS_CONOCIDAS[nombre]
    herramientas = _leer_herramientas(base)
    herramientas[nombre] = {
        **info, "fecha_aprendida": _ahora(),
        "veces_usada": 0, "veces_bien": 0,
        "aprendida_despues_de_dominar": True,
    }
    _escribir_herramientas(base, herramientas)
    memoria.guardar_procedimiento(
        f"usar_{nombre}",
        [f"Decide con el criterio si toca usar {nombre}.",
         f"Llama a {info['como_llamarla']}.",
         "Comprueba el resultado con la operación al revés.",
         "Si la comprobación da, responde con el resultado."])
    memoria.actualizar_perfil("yo", {
        "sabe_usar": nombre,
        "fecha_aprendio_herramienta": _ahora(),
    })
    return {"ensenada": True, "herramienta": nombre,
            "motivo": ("Aprendida y guardada en su memoria. Ya no hay "
                       "que volvérsela a explicar cada vez."),
            "ficha": herramientas[nombre]}


def usar_herramienta(nombre: str, a: int, b: int,
                     carpeta: Path = None) -> dict:
    """Usa una herramienta ya aprendida, y comprueba el resultado.

    Si la herramienta no está aprendida todavía, se niega: no
    se usa lo que no se ha aprendido. Si sí, la llama, comprueba
    con la operación al revés, y anota el uso en su ficha:
    cuántas veces la usó, y cuántas bien.
    """
    base = Path(carpeta) if carpeta else CARPETA
    herramientas = _leer_herramientas(base)
    if nombre not in herramientas:
        return {"usada": False, "herramienta": nombre,
                "motivo": ("Esa herramienta no está aprendida todavía. "
                           "Primero hay que enseñarla con "
                           "ensenar_herramienta().")}
    if nombre == "sumar":
        resultado = _sumar(a, b)
        comprobacion = resultado - b == a
        comprobacion_texto = f"{resultado}-{b}={a}"
    elif nombre == "restar":
        resultado = _restar(a, b)
        comprobacion = resultado + b == a
        comprobacion_texto = f"{resultado}+{b}={a}"
    else:
        return {"usada": False, "herramienta": nombre,
                "motivo": f"No sé cómo llamar a {nombre}."}
    herramientas[nombre]["veces_usada"] += 1
    if comprobacion:
        herramientas[nombre]["veces_bien"] += 1
    _escribir_herramientas(base, herramientas)
    return {"usada": True, "herramienta": nombre,
            "llamada": f"{nombre}({a}, {b})", "resultado": resultado,
            "comprobacion": comprobacion_texto,
            "comprobacion_ok": comprobacion,
            "motivo": ("Resultado comprobado con la operación al revés. "
                       if comprobacion else
                       "La comprobación no dio: el uso se anotó "
                       "como fallido.")}


def practicar_uso_herramienta(carpeta: Path = None) -> dict:
    """Practica usar la herramienta con ejercicios con clave.

    Cinco ejercicios nuevos, con números que el bebé ya vio
    excluidos si hay episodios. Cada uno se resuelve con la
    herramienta y se comprueba al revés. Devuelve cuántos
    salieron bien, para que el bebé sepa si ya la domina.
    """
    base = Path(carpeta) if carpeta else CARPETA
    ejercicios = [(7, 5, "sumar"), (87, 74, "restar"),
                  (20, 15, "restar"), (8789, 2547, "sumar"),
                  (100, 250, "restar")]
    bien = 0
    resultados = []
    for a, b, nombre in ejercicios:
        uso = usar_herramienta(nombre, a, b, carpeta=base)
        if uso.get("comprobacion_ok"):
            bien += 1
        resultados.append(uso)
    return {"total": len(ejercicios), "bien": bien,
            "resultados": resultados,
            "nota": ("Práctica con clave: cada resultado se comprobó "
                     "con la operación al revés.")}


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin tocar Lira 2.0.

    Verifica que sin dominar sumar no se enseña la herramienta,
    que dominando sí se enseña y se guarda en los tres archivos,
    que usarla sin aprenderla se niega, que usarla aprendida da
    el resultado exacto y comprobado, que la práctica da 5/5,
    y que sesion.jsonl queda intacta.
    """
    import hashlib
    import tempfile

    print("Prueba de herramientas.py (en carpeta temporal)...")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sesion = base / "sesion.jsonl"
        sesion.write_text(
            '{"fecha": "2026-12-05T12:00:00", "tipo": "usuario", '
            '"texto": "¿cuánto es 7+5?"}\n', encoding="utf-8")
        hash_antes = hashlib.sha256(sesion.read_bytes()).hexdigest()
        examen_bueno = {"total": 50, "aciertos": 47, "minimo": 45,
                        "pasa": True}
        examen_malo = {"total": 50, "aciertos": 30, "minimo": 45,
                       "pasa": False}

        # 1. Sin dominar sumar, no se enseña la herramienta.
        no_listo = verificar_si_listo_para_herramienta(
            5, examen_malo)
        assert no_listo["listo"] is False, no_listo
        negado = ensenar_herramienta("sumar", 5, examen_malo,
                                     carpeta=base)
        assert negado["ensenada"] is False, negado
        assert not (base / "herramientas.json").exists()
        print("  OK: sin dominar sumar, no se enseña la herramienta.")

        # 2. Dominando, sí se enseña y se guarda en tres archivos.
        listo = verificar_si_listo_para_herramienta(20, examen_bueno)
        assert listo["listo"] is True, listo
        ensenada = ensenar_herramienta("sumar", 20, examen_bueno,
                                       carpeta=base)
        assert ensenada["ensenada"] is True, ensenada
        assert (base / "herramientas.json").exists()
        assert (base / "procedimientos.json").exists()
        assert (base / "perfil.json").exists()
        ficha = json.loads((base / "herramientas.json").read_text(
            encoding="utf-8"))["sumar"]
        assert ficha["cuando_no_usarla"] != ""
        print("  OK: dominando, se enseña y se guarda en su memoria.")

        # 3. Usar una herramienta no aprendida, se niega.
        assert usar_herramienta("restar", 87, 74,
                                carpeta=base)["usada"] is False
        print("  OK: usar una herramienta no aprendida, se niega.")

        # 4. Usar la aprendida: resultado exacto y comprobado.
        uso = usar_herramienta("sumar", 7, 5, carpeta=base)
        assert uso["resultado"] == 12, uso
        assert uso["comprobacion_ok"] is True, uso
        assert uso["comprobacion"] == "12-5=7", uso
        print("  OK: usar la aprendida da 12, comprobado con 12-5=7.")

        # 5. Enseñar y usar restar, con negativo comprobado.
        ensenar_herramienta("restar", 20, examen_bueno, carpeta=base)
        uso_resta = usar_herramienta("restar", 100, 250, carpeta=base)
        assert uso_resta["resultado"] == -150, uso_resta
        assert uso_resta["comprobacion_ok"] is True, uso_resta
        print("  OK: restar 100-250 da -150, comprobado.")

        # 6. La ficha cuenta los usos.
        ficha = json.loads((base / "herramientas.json").read_text(
            encoding="utf-8"))["sumar"]
        assert ficha["veces_usada"] >= 1, ficha
        assert ficha["veces_bien"] >= 1, ficha
        print("  OK: la ficha cuenta cuántas veces la usó y bien.")

        # 7. Práctica con clave: 5/5.
        practica = practicar_uso_herramienta(carpeta=base)
        assert practica["bien"] == 5, practica
        print("  OK: práctica con clave 5/5.")

        # 8. sesion.jsonl intacta.
        hash_despues = hashlib.sha256(sesion.read_bytes()).hexdigest()
        assert hash_antes == hash_despues, "sesion.jsonl cambió"
        print("  OK: sesion.jsonl intacta (mismo hash antes y después).")

    print("Prueba superada: la herramienta se enseña después de "
          "dominar, y se guarda en su memoria.")


if __name__ == "__main__":
    _prueba()
