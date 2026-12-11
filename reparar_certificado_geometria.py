# Reparación del certificado de geometría (2026-12-07).
# Hallazgo: el 2026-12-06 a las 15:01 Estrella ganó su 8º
# certificado, "geometría: áreas de figuras, 20/20", pero el
# archivo quedó vacío: el tema trae ":" y Windows no lo acepta
# en un nombre de archivo. Quedó un archivo vacío "geometria"
# (0 bytes, 2026-12-06 15:01) y el perfil contaba solo 7.
#   1. El nombre de archivo ahora quita los caracteres que
#      Windows prohíbe (: < > " / \ | ? *).
#   2. Se borra el archivo vacío roto.
#   3. Se repone el certificado con los datos registrados ese día
#      (tema, 20/20, mínimo 20, fecha 2026-12-06T15:01:00,
#      examinador Gemini, maestro Rubén): no se inventa nada, es
#      lo que el bebé ganó en vivo y quedó anotado.
#   4. Se sincroniza el perfil: deben quedar 8 certificados.
import json
from pathlib import Path

from certificar import CARPETA_CERTIFICADOS, sincronizar_perfil

BASE = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
p = BASE / "certificar.py"
t = p.read_text(encoding="utf-8")
viejo = (
    '    nombre = tema.lower().replace(" ", "_").replace("á", "a") \\\n'
    '        .replace("é", "e").replace("í", "i").replace("ó", "o") \\\n'
    '        .replace("ú", "u")'
)
# El cálculo del nombre aparece dos veces: en emitir_certificado
# y en invalidar_certificado. Las dos se arreglan igual: una
# función común que quita los caracteres que Windows prohíbe
# (: < > " / \ | ? *).
assert t.count(viejo) == 2, t.count(viejo)
t = t.replace(viejo, '    nombre = _nombre_archivo(tema)')
ayuda = '''
def _nombre_archivo(tema: str) -> str:
    """Nombre de archivo seguro para un tema.

    Sin ":" ni los demás caracteres que Windows prohíbe: el
    2026-12-06 el certificado de "geometría: áreas de figuras"
    quedó en un archivo vacío porque el ":" rompió la escritura.
    """
    nombre = tema.lower().replace(" ", "_").replace("á", "a") \\
        .replace("é", "e").replace("í", "i").replace("ó", "o") \\
        .replace("ú", "u")
    for prohibido in ":<>\\"/\\\\|?*":
        nombre = nombre.replace(prohibido, "")
    return nombre

'''
ancla = 'def emitir_certificado(tema: str, aciertos: int, total: int,'
assert t.count(ancla) == 1
t = t.replace(ancla, ayuda.strip("\n") + "\n\n\n" + ancla)
p.write_text(t, encoding="utf-8")
print("Nombre de archivo arreglado en emitir e invalidar.")

roto = CARPETA_CERTIFICADOS / "geometria"
if roto.exists() and roto.stat().st_size == 0:
    roto.unlink()
    print("Archivo vacío roto borrado.")

tema = "geometría: áreas de figuras"
certificado = {
    "tema": tema,
    "aciertos": 20,
    "total": 20,
    "minimo": 20,
    "fecha": "2026-12-06T15:01:00",
    "examinador": "Gemini",
    "maestro": "Rubén",
    "texto": "El bebé IA aprobó geometría: áreas de figuras: 20/20, mínimo 20.",
}
nombre = "geometria_areas_de_figuras"
with (CARPETA_CERTIFICADOS / f"{nombre}.json").open(
        "w", encoding="utf-8") as archivo:
    json.dump(certificado, archivo, ensure_ascii=False, indent=2)
    archivo.write("\n")
texto_md = (
    "# Certificado\n\n"
    "El bebé IA aprobó **geometría: áreas de figuras**.\n\n"
    "- Resultado: 20/20 (mínimo 20)\n"
    "- Fecha: 2026-12-06T15:01:00\n"
    "- Examinador: Gemini\n"
    "- Maestro: Rubén\n\n"
    "¡Felicidades, bebé! 🎉\n"
)
with (CARPETA_CERTIFICADOS / f"{nombre}.md").open(
        "w", encoding="utf-8") as archivo:
    archivo.write(texto_md)
perfil = sincronizar_perfil()
print("Certificado de geometría repuesto.")
print("Certificados en perfil:", perfil["yo"]["certificados"])
print("sabe_hacer:", len(perfil["yo"]["sabe_hacer"]), "temas")
