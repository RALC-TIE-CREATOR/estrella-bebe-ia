# Certificados del bebé IA — como en la escuela
# Cuando el bebé aprueba un examen difícil, se le da un
# certificado, con fecha, tema, resultado y quién lo examinó.
# No es un adorno: es el registro de que dominó algo, con
# la clave comprobada, no porque lo dijo el modelo.
#
# Un certificado solo se emite si el examen pasa de verdad:
# examen ciego de 50, mínimo 45, o 20 bien practicando solo.
# Si no pasa, no hay certificado, hay que seguir practicando.
#
# Archivos:
#   certificados/<tema>.json — el certificado en datos
#   certificados/<tema>.md   — el certificado para leer

import json
from datetime import datetime
from pathlib import Path

CARPETA = Path(__file__).parent
CARPETA_CERTIFICADOS = CARPETA / "certificados"


def _clave_tema(tema: str) -> str:
    """El tema sin acentos y en minúsculas, para comparar.

    El 2026-12-07 el perfil tenía dos veces lo mismo, "calcular
    áreas de figuras geométricas" y "calcular áreas de figuras
    geometricas": con acento y sin acento son el mismo tema.
    """
    import unicodedata
    texto = "".join(c for c in unicodedata.normalize("NFD", tema or "")
                    if unicodedata.category(c) != "Mn")
    return texto.lower().strip()


def _nombre_archivo(tema: str) -> str:
    """Nombre de archivo seguro para un tema.

    Sin ":" ni los demás caracteres que Windows prohíbe: el
    2026-12-06 el certificado de "geometría: áreas de figuras"
    quedó en un archivo vacío porque el ":" rompió la escritura.
    """
    nombre = tema.lower().replace(" ", "_").replace("á", "a") \
        .replace("é", "e").replace("í", "i").replace("ó", "o") \
        .replace("ú", "u")
    for prohibido in ":<>\"/\\|?*":
        nombre = nombre.replace(prohibido, "")
    return nombre


def emitir_certificado(tema: str, aciertos: int, total: int,
                       minimo: int, examinador: str = "Gemini",
                       maestro: str = "Rubén") -> dict:
    """Emite un certificado si el examen pasa. Si no pasa,
    devuelve {"error": ...} y no crea ningún archivo."""
    if aciertos < minimo:
        return {"error": f"No aprueba: {aciertos}/{total}, "
                         f"mínimo {minimo}. A seguir practicando."}
    CARPETA_CERTIFICADOS.mkdir(exist_ok=True)
    fecha = datetime.now().isoformat(timespec="seconds")
    nombre = _nombre_archivo(tema)
    certificado = {
        "tema": tema,
        "aciertos": aciertos,
        "total": total,
        "minimo": minimo,
        "fecha": fecha,
        "examinador": examinador,
        "maestro": maestro,
        "texto": f"El bebé IA aprobó {tema}: {aciertos}/{total}, "
                 f"mínimo {minimo}.",
    }
    with (CARPETA_CERTIFICADOS / f"{nombre}.json").open(
            "w", encoding="utf-8") as archivo:
        json.dump(certificado, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    texto_md = (
        f"# Certificado\n\n"
        f"El bebé IA aprobó **{tema}**.\n\n"
        f"- Resultado: {aciertos}/{total} (mínimo {minimo})\n"
        f"- Fecha: {fecha}\n"
        f"- Examinador: {examinador}\n"
        f"- Maestro: {maestro}\n\n"
        f"¡Felicidades, bebé! 🎉\n"
    )
    with (CARPETA_CERTIFICADOS / f"{nombre}.md").open(
            "w", encoding="utf-8") as archivo:
        archivo.write(texto_md)
    # El perfil se actualiza solo: certificados = cuántos válidos
    # tiene ahora, y sabe_hacer suma el tema si no estaba. Antes
    # nadie lo hacía, y el perfil se quedó en 6 con 7 certificados.
    try:
        from identidad import actualizar_yo, leer_yo
        yo = leer_yo() or {}
        sabe = list(yo.get("sabe_hacer", []))
        claves = {_clave_tema(t) for t in sabe}
        if _clave_tema(tema) not in claves:
            sabe.append(tema)
        actualizar_yo({"certificados": len(listar_certificados()),
                       "sabe_hacer": sabe})
    except Exception:
        pass
    return certificado


def sincronizar_perfil() -> dict:
    """Deja el perfil al día con los certificados que existen.

    Para corregir el número viejo (6 con 7 certificados) sin
    esperar al próximo certificado nuevo.
    """
    from identidad import actualizar_yo, leer_yo
    yo = leer_yo() or {}
    sabe = list(yo.get("sabe_hacer", []))
    # Limpia duplicados viejos (con acento y sin acento) y suma
    # los temas de los certificados que falten, sin repetir.
    limpio = []
    claves = set()
    for tema in sabe:
        if _clave_tema(tema) not in claves:
            claves.add(_clave_tema(tema))
            limpio.append(tema)
    sabe = limpio
    for certificado in listar_certificados():
        tema = certificado.get("tema", "")
        if _clave_tema(tema) not in claves:
            claves.add(_clave_tema(tema))
            sabe.append(tema)
    return actualizar_yo({"certificados": len(listar_certificados()),
                          "sabe_hacer": sabe})


def listar_certificados() -> list:
    """Los certificados que ya tiene, en datos."""
    if not CARPETA_CERTIFICADOS.exists():
        return []
    certificados = []
    for archivo in sorted(CARPETA_CERTIFICADOS.glob("*.json")):
        with archivo.open(encoding="utf-8") as f:
            certificado = json.load(f)
        # Un certificado marcado como no válido (por ejemplo el
        # 20/184 de multiplicar por 2 cifras) no cuenta: no
        # bloquea volver a aprender el tema.
        if certificado.get("valido", True):
            certificados.append(certificado)
    return certificados


def invalidar_certificado(tema: str, motivo: str) -> dict:
    """Marca un certificado como no válido, sin borrarlo: queda
    guardado como historia, con el motivo."""
    nombre = _nombre_archivo(tema)
    archivo = CARPETA_CERTIFICADOS / f"{nombre}.json"
    if not archivo.exists():
        return {"error": f"No hay certificado de {tema}."}
    with archivo.open(encoding="utf-8") as f:
        certificado = json.load(f)
    certificado["valido"] = False
    certificado["motivo_invalido"] = motivo
    with archivo.open("w", encoding="utf-8") as f:
        json.dump(certificado, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return certificado


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Prueba en carpeta temporal, sin Ollama y sin Gemini."""
    import tempfile

    print("Prueba de certificar.py (en carpeta temporal)...")
    global CARPETA_CERTIFICADOS
    real = CARPETA_CERTIFICADOS
    try:
        with tempfile.TemporaryDirectory() as tmp:
            CARPETA_CERTIFICADOS = Path(tmp) / "certificados"
            # 1. Si no pasa, no hay certificado.
            fallo = emitir_certificado("sumar", 40, 50, 45)
            assert "error" in fallo, fallo
            assert listar_certificados() == []
            print("  OK: si no pasa, no hay certificado.")
            # 2. Si pasa, hay certificado en .json y en .md.
            ok = emitir_certificado("sumar por columnas", 47, 50, 45)
            assert ok["aciertos"] == 47, ok
            assert len(listar_certificados()) == 1
            assert (CARPETA_CERTIFICADOS /
                    "sumar_por_columnas.md").exists()
            print("  OK: si pasa, hay certificado, en datos y para leer.")
            # 3. Con acento y sin acento es el mismo tema: no se repite.
            assert _clave_tema("calcular áreas de figuras geométricas") == \
                _clave_tema("calcular áreas de figuras geometricas")
            print("  OK: con acento y sin acento es el mismo tema.")
    finally:
        CARPETA_CERTIFICADOS = real

    print("Prueba superada: el bebé se gana su certificado, como en la escuela.")


if __name__ == "__main__":
    _prueba()
