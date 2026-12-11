# Pieza 9: aprender solo — el bebé aprende lo que Rubén le dice
# Rubén pone el objetivo, por ejemplo "aprende a sumar", y el
# bebé hace el resto solo, en bucle:
#   1. Pide una lección a Gemini (pieza 8), con 5 ejercicios y clave.
#   2. Practica cada ejercicio A MANO, sin calculadora: el modelo
#      responde solo el número, y Python corrige con la clave.
#   3. Cuenta cuántos lleva bien. Si falla, guarda un episodio
#      con lo que le enseñó el error.
#   4. Pide otra lección, y repite hasta llegar a la meta
#      (20 bien, la decisión 3) o hasta 4 lecciones.
#   5. Al llegar, se duerme solo a consolidar (pieza 3) y te dice
#      cuántas reglas nuevas hizo.
#
# El bebé NO decide qué aprender: el tema lo pone Rubén.
# "Aprende a sumar" es el primer objetivo. Después vendrán
# restar, y lo que Rubén le diga.
#
# Sin Ollama, no finge que practicó: lo dice claro.
# Sin llave de Gemini, tampoco: pide la lección y, si no hay,
# usa la lección guardada en leccion_gemini.json, si existe.

import json
from pathlib import Path

from certificar import emitir_certificado, listar_certificados
from comunicacion import leer_leccion, pedir_leccion
from consolidar import consolidar
from memoria import guardar_episodio

CARPETA = Path(__file__).parent
META = 20
# 20 lecciones: con la racha de 20 seguidos, un fallo reinicia
# la cuenta, así que hacen falta más ejercicios para llegar.
# Con 10 lecciones solo hay 50 ejercicios, y una racha rota
# tarde ya no se recupera. 20 lecciones dan margen de sobra
# para aprender de verdad, no para llegar a la fuerza.
MAX_LECCIONES = 20


def _responder_con_ollama(pregunta: str, tema: str = "",
                         pista: str = "") -> str:
    """El bebé responde a mano, solo el número, sin calculadora.

    `pista` es la corrección de su propio error anterior en este
    mismo ejercicio ("la vez pasada dijiste 40 y era 46...").
    Sin pista, el repaso repetía el mismo fallo cientos de veces.
    """
    try:
        import ollama
    except ImportError:
        return ""
    # Parche 5: "signo" NO va paso a paso — ese formato es el
    # que produce el eco (el modelo repite el ejercicio). Solo
    # los problemas en varios pasos usan el formato largo.
    es_problema = "problema" in (tema or "").lower()
    es_signos = "signo" in (tema or "").lower()
    instruccion = ("Resuelve paso a paso, un paso por línea, sin "
                   "saltarte ningún paso, y termina con el número "
                   "resultado solo en la última línea."
                   if es_problema else
                   "Responde SOLO con el número resultado, sin texto.")
    # La regla en el prompt: la lección la trae en su
    # "explicacion", pero la práctica solo pasaba el ejercicio
    # pelado y el bebé no sabía cuál era el primer paso en
    # "-A-B", así que repetía la pregunta. Con la regla delante,
    # el primer paso ya no es un misterio.
    regla = ("Regla de los signos: si los dos números son "
             "negativos, se suman y el resultado queda negativo. "
             "Si los signos son distintos, se resta el chico del "
             "grande y el resultado lleva el signo del grande. "
             "Si los dos son positivos, se suman. "
             if es_signos else "")
    texto_usuario = pregunta if es_problema else f"¿cuánto es {pregunta}?"
    if pista:
        texto_usuario = (f"{pista}\nAhora hazlo tú: {texto_usuario}")
    try:
        respuesta = ollama.chat(
            model="estrella-suma-resta-signos-multiplicar",
            messages=[
                {"role": "system", "content": "Eres un bebé IA "
                 f"aprendiendo a {tema or 'sumar por columnas con llevada'}. "
                 f"{regla}{instruccion}"},
                {"role": "user", "content": texto_usuario},
            ],
            think=False, options={"temperature": 0})
        return (respuesta.message.content or "").strip()
    except Exception:
        return ""


def _tema_cercano(tema_guardado: str, tema_pedido: str) -> bool:
    """¿La lección guardada es del tema que se pidió?

    Compara palabras: "multiplicar por columnas" no es
    "problemas en varios pasos", aunque los dos usen números.
    """
    guardado = set((tema_guardado or "").lower().split())
    pedido = set((tema_pedido or "").lower().split())
    comunes = guardado & pedido - {"por", "con", "de", "en", "a"}
    return len(comunes) >= 1


def _leccion_de_mama(tema: str, ya_usada: bool):
    """Lección de mamá (pieza 14), si ella dio una de este tema.

    Primera ronda: usa la lección guardada en
    leccion_kalinda.json. Después: le pide una lección NUEVA
    a mamá (espera 180 s). Si mamá no contesta, devuelve
    {"error": ...} y NO se practica a ciegas. Si mamá nunca
    dio lección de este tema, devuelve None y se sigue con
    Gemini como siempre.
    """
    from preguntar_a_kalinda import pedir_leccion_a_kalinda
    archivo = CARPETA / "leccion_kalinda.json"
    if not archivo.exists():
        return None
    try:
        guardada = json.loads(archivo.read_text(
            encoding="utf-8"))
    except Exception:
        return None
    if not _tema_cercano(guardada.get("tema", ""), tema):
        return None
    if not ya_usada:
        return guardada
    return pedir_leccion_a_kalinda(tema, espera_maxima=180)


def aprender_solo(tema: str = "sumar por columnas con llevada",
                  meta: int = META, responder=None,
                  usar_enrutador: bool = False) -> dict:
    """Aprende un tema solo, hasta la meta de aciertos.

    `responder` es la función que contesta a mano; por defecto
    usa Ollama. En la prueba se pasa una función falsa, para
    no depender del modelo.
    Con `usar_enrutador=True` (solo en el venv de WSL, pieza 18)
    la práctica usa el adaptador dedicado del tema en vez de
    Ollama.
    """
    # Si ya tiene el certificado de este tema, no vuelve a
    # aprenderlo desde cero: ya lo domina. Repasar es otra cosa,
    # y se hace con un examen, no re-aprendiendo.
    for certificado in listar_certificados():
        if certificado.get("tema", "").lower() == tema.lower():
            return {"tema": tema, "bien": 0, "mal": 0,
                    "ya_aprendido": True,
                    "certificado": certificado,
                    "error": f"ya sé {tema}, tengo mi certificado "
                             f"del {certificado.get('fecha', '')}"}
    # El respondedor por defecto necesita el tema, para que el
    # modelo sepa qué está practicando (sumar, restar...).
    via = "ollama"
    if responder is None and usar_enrutador:
        # Pieza 18: práctica enrutada (solo en el venv de WSL,
        # que es donde viven torch y la GPU). Si el tema no tiene
        # adaptador, no se cae a Ollama: se para y se dice claro.
        from enrutador import AdaptadorRoto, Enrutador, SinAdaptador
        try:
            enrutador = Enrutador(carpeta=CARPETA)
            clave = enrutador.preparar(tema)
            responder = enrutador.respondedor_para(tema)
            via = f"enrutado:{clave}"
        except (SinAdaptador, AdaptadorRoto) as error:
            return {"tema": tema, "bien": 0, "mal": 0, "racha": 0,
                    "error": str(error)}
    if responder is None:
        responder = lambda pregunta, pista="": _responder_con_ollama(
            pregunta, tema, pista)
    bien = 0
    mal = 0
    # Racha: aciertos SEGUIDOS, sin fallar en medio. Un fallo la
    # reinicia a 0. Es lo que certifica, no el total de bien.
    racha = 0
    lecciones = 0
    ejercicios_hechos = []
    # Aprender de sus errores: los ejercicios que falla se
    # guardan en repaso, y se vuelven a practicar en la
    # siguiente lección, antes que los nuevos. Así no solo
    # cuenta el fallo, lo vuelve a intentar hasta hacerlo bien.
    repaso = []
    mama_usada = False
    while racha < meta and lecciones < MAX_LECCIONES:
        leccion = _leccion_de_mama(tema, mama_usada)
        if leccion is not None:
            mama_usada = True
            if "error" in leccion:
                return {"tema": tema, "bien": bien,
                        "mal": mal, "racha": racha,
                        "error": "mamá no contestó: "
                                 f"{leccion.get('error', '')}. "
                                 "No practico sin lección."}
        else:
            leccion = pedir_leccion(tema)
        if "error" in leccion:
            # La maestra no contestó: NO practicar con la lección
            # vieja guardada si es de otro tema. El 2026-12-06
            # eso hizo practicar 20 lecciones de problemas viejos
            # cuando se pidió multiplicar por 2 cifras, 630 fallos.
            guardada = leer_leccion()
            if _tema_cercano(guardada.get("tema", ""), tema):
                leccion = guardada
            else:
                return {"tema": tema, "bien": bien, "mal": mal,
                        "racha": racha,
                        "error": "la maestra no contestó: "
                                 f"{leccion.get('error', '')}. "
                                 "La lección guardada es de otro tema "
                                 f"({guardada.get('tema', 'sin tema')}), "
                                 "así que no practico con ella. Pon la "
                                 "llave de Gemini en esta misma ventana "
                                 "y vuelve a intentarlo."}
            if not leccion.get("ejercicios"):
                return {"tema": tema, "bien": bien, "mal": mal,
                        "racha": racha,
                        "error": leccion.get("error", "sin lección")}
        if not leccion.get("ejercicios"):
            # Lección vacía: no contar 4 lecciones con 0/0, como
            # te pasó con restar. Decirlo claro y parar.
            return {"tema": tema, "bien": bien, "mal": mal,
                    "error": "la lección vino vacía, sin ejercicios"}
        lecciones += 1
        # Primero el repaso de lo que falló, luego lo nuevo.
        ejercicios = list(repaso) + list(leccion.get("ejercicios", []))
        repaso = []
        for ejercicio in ejercicios:
            if racha >= meta:
                break
            pregunta = ejercicio["pregunta"]
            clave = int(ejercicio["respuesta"])
            # Si viene de repaso, lleva su pista: qué dijo mal la
            # vez pasada y cuáles son los pasos correctos. Sin
            # ella, repetía el mismo fallo cientos de veces.
            # Si el ejercicio trae fórmula (geometría), la pista es
            # la fórmula con sus datos: así aprende a aplicarla.
            pista = ejercicio.get("pista", "")
            if ejercicio.get("formula") and ejercicio.get("datos"):
                pista = (f"Usa la fórmula {ejercicio['formula']} con "
                         f"los datos {ejercicio['datos']}. " + pista)
            texto = responder(pregunta, pista)
            # La respuesta es el ÚLTIMO número que dice el bebé,
            # no todos los dígitos juntos: en un problema en varios
            # pasos, "40, 34, 46" no es 403446, es 46. Si no hay
            # número, es fallo.
            import re
            numeros = re.findall(r"-?\d+", texto)
            try:
                respuesta = int(numeros[-1]) if numeros else None
            except ValueError:
                respuesta = None
            if respuesta == clave:
                bien += 1
                racha += 1
            else:
                mal += 1
                # Un fallo rompe la racha: hay que hacer 20
                # seguidos, no 20 a la larga. Si no, un 20/184
                # también certificaría, y eso no es dominar.
                racha = 0
                pasos = ejercicio.get("pasos")
                que_enseno = (
                    f"Me equivoqué: dije {respuesta}, era {clave}. "
                    f"Los pasos correctos son {', '.join(pasos)}."
                    if pasos else
                    f"Me equivoqué: dije {respuesta}, era {clave}, "
                    f"tengo que repasar.")
                # Lo vuelve a intentar en la siguiente lección,
                # PERO con su pista: la vez pasada dijo esto, era
                # esto, y estos son los pasos correctos. Antes el
                # repaso no llevaba la pista y repetía el fallo.
                ejercicio_repaso = dict(ejercicio)
                ejercicio_repaso["pista"] = (
                    f"La vez pasada en este ejercicio dijiste "
                    f"{respuesta} y era {clave}. "
                    f"{que_enseno} Hazlo paso a paso, sin saltarte "
                    f"ningún paso.")
                repaso.append(ejercicio_repaso)
                guardar_episodio({
                    "objetivo": f"aprender a {tema}",
                    "pregunta": pregunta,
                    "resultado": respuesta,
                    "juicio_del_bebe": f"Dije {respuesta}, era {clave}.",
                    # "confirmado: clave" — con esa palabra, el sueño
                    # sí lo reconoce como verificado y puede
                    # convertirlo en regla. Antes decía solo "clave",
                    # y el sueño lo dejaba pendiente para siempre.
                    "verificacion": f"confirmado: clave: {clave}",
                    "que_enseno": que_enseno,
                })
            ejercicios_hechos.append(
                {"pregunta": pregunta, "respuesta": respuesta,
                 "clave": clave, "bien": respuesta == clave})
    resultado = {"tema": tema, "bien": bien, "mal": mal,
                 "racha": racha, "racha_maxima": racha,
                 "lecciones": lecciones, "responder": via,
                 "ejercicios": ejercicios_hechos}
    if racha >= meta:
        # En la misma carpeta del bebé (en la prueba, la temporal),
        # no en la carpeta de consolidar.py.
        sueno = consolidar(modo="a_dormir", carpeta=CARPETA)
        resultado["dormido"] = True
        resultado["reglas_nuevas"] = len(sueno["reglas_nuevas"])
        resultado["pendientes"] = sueno["pendientes"]
        # Como en la escuela: si aprueba, se gana su certificado.
        # El certificado es de la racha: 20/20, mínimo 20.
        # El total de bien y mal queda en el informe, no en el
        # certificado: un 20/184 no es dominar el tema.
        certificado = emitir_certificado(
            tema, meta, meta, meta)
        resultado["certificado"] = certificado
    else:
        resultado["dormido"] = False
    return resultado


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin Gemini.

    Con un respondedor falso que acierta 4 de 5: verifica que
    cuenta bien, que el fallo se guarda como episodio, que la
    racha se reinicia al fallar, y que con meta 4 seguidos se
    duerme y consolida.
    """
    import tempfile

    print("Prueba de aprender_solo.py (en carpeta temporal)...")
    # Apuntar los archivos a la carpeta temporal, para no tocar
    # los de verdad.
    import certificar
    import comunicacion
    import consolidar as cons
    import memoria
    global CARPETA
    carpeta_real = CARPETA
    try:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            CARPETA = base
            certificar.CARPETA_CERTIFICADOS = base / "certificados"
            comunicacion.ARCHIVO_PREGUNTAS = base / "preguntas.jsonl"
            comunicacion.ARCHIVO_RESPUESTAS = base / "respuestas.jsonl"
            comunicacion.ARCHIVO_LECCION = base / "leccion_gemini.json"
            memoria.ARCHIVO_EPISODIOS = base / "episodios.jsonl"
            memoria.ARCHIVO_REGLAS = base / "reglas.json"
            memoria.ARCHIVO_PROCEDIMIENTOS = base / "procedimientos.json"
            memoria.ARCHIVO_PERFIL = base / "perfil.json"
            cons.ARCHIVO_EPISODIOS = base / "episodios.jsonl"
            cons.ARCHIVO_REGLAS = base / "reglas.json"

            # Lección guardada, para no llamar a Gemini.
            import json
            leccion = {
                "tema": "sumar por columnas",
                "explicacion": "Suma las unidades y lleva si pasas de 9.",
                "ejercicios": [
                    {"pregunta": "27+15", "respuesta": 42},
                    {"pregunta": "38+26", "respuesta": 64},
                    {"pregunta": "145+27", "respuesta": 172},
                    {"pregunta": "59+38", "respuesta": 97},
                    {"pregunta": "47+35", "respuesta": 82},
                ],
            }
            with (base / "leccion_gemini.json").open(
                    "w", encoding="utf-8") as archivo:
                json.dump(leccion, archivo, ensure_ascii=False)
            # Sin llave, pedir_leccion falla y usa la guardada.
            import os
            os.environ.pop("GEMINI_API_KEY", None)

            # El falso aprende de su error: la primera vez que
            # ve 38+26 dice 65, y después de fallar lo hace bien.
            # Así la racha sí se puede completar: con un error
            # fijo e imposible de corregir, ninguna racha llegaría
            # a 4 seguidos y la prueba giraría 20 lecciones.
            fallos = set()

            def responder_falso(pregunta: str, pista: str = "") -> str:
                if pregunta == "38+26" and pregunta not in fallos:
                    fallos.add(pregunta)
                    return "65"
                return str(eval(pregunta))  # noqa: S307 - solo en la prueba

            resultado = aprender_solo(
                "sumar por columnas con llevada", meta=4,
                responder=responder_falso)
            assert resultado["bien"] == 5, resultado
            assert resultado["mal"] == 1, resultado
            assert resultado["racha"] == 4, resultado
            assert resultado["dormido"] is True, resultado
            assert resultado.get("certificado", {}).get("aciertos") == 4
            assert resultado.get("certificado", {}).get("total") == 4
            assert len(memoria.leer_episodios()) >= 1
            print("  OK: practica a mano, cuenta bien y mal, "
                  "y el fallo queda como episodio.")
            print("  OK: al llegar a la meta, se duerme solo a consolidar "
                  "y se gana su certificado.")
            # 3. Si ya tiene el certificado, no vuelve a
            # aprenderlo desde cero.
            otra_vez = aprender_solo(
                "sumar por columnas con llevada", meta=4,
                responder=responder_falso)
            assert otra_vez.get("ya_aprendido") is True, otra_vez
            print("  OK: si ya tiene el certificado, no re-aprende, "
                  "lo dice claro.")
    finally:
        CARPETA = carpeta_real

    print("Prueba superada: el bebé aprende solo lo que Rubén le dice.")


if __name__ == "__main__":
    _prueba()
