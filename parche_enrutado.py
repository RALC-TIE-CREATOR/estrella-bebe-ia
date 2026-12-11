"""Parche pieza 18: enchufa el enrutado en aprender_solo y aprender_nuevo.

Cambio mínimo: solo el respondedor por defecto (optativo,
usar_enrutador=True) y el gate de "es el bebé" para el certificado.
El agente (agente_bebe.py) NO se toca. Cada edición exige que el
texto viejo aparezca exactamente una vez; si no, se para sin tocar
nada.
"""

from pathlib import Path

CARPETA = Path(__file__).parent


def _editar(ruta: Path, viejo: str, nuevo: str, nombre: str) -> None:
    texto = ruta.read_text(encoding="utf-8")
    veces = texto.count(viejo)
    assert veces == 1, f"{nombre}: el texto viejo aparece {veces} veces"
    ruta.write_text(texto.replace(viejo, nuevo), encoding="utf-8")
    print(f"  OK: {nombre}")


def main() -> None:
    solo = CARPETA / "aprender_solo.py"
    _editar(
        solo,
        ("def aprender_solo(tema: str = \"sumar por columnas con llevada\",\n"
         "                  meta: int = META, responder=None) -> dict:"),
        ("def aprender_solo(tema: str = \"sumar por columnas con llevada\",\n"
         "                  meta: int = META, responder=None,\n"
         "                  usar_enrutador: bool = False) -> dict:"),
        "aprender_solo: firma con usar_enrutador")
    _editar(
        solo,
        ("    `responder` es la función que contesta a mano; por defecto\n"
         "    usa Ollama. En la prueba se pasa una función falsa, para\n"
         "    no depender del modelo.\n"
         "    \"\"\""),
        ("    `responder` es la función que contesta a mano; por defecto\n"
         "    usa Ollama. En la prueba se pasa una función falsa, para\n"
         "    no depender del modelo.\n"
         "    Con `usar_enrutador=True` (solo en el venv de WSL, pieza 18)\n"
         "    la práctica usa el adaptador dedicado del tema en vez de\n"
         "    Ollama.\n"
         "    \"\"\""),
        "aprender_solo: docstring")
    _editar(
        solo,
        ("    # El respondedor por defecto necesita el tema, para que el\n"
         "    # modelo sepa qué está practicando (sumar, restar...).\n"
         "    if responder is None:\n"
         "        responder = lambda pregunta, pista=\"\": _responder_con_ollama(\n"
         "            pregunta, tema, pista)"),
        ("    # El respondedor por defecto necesita el tema, para que el\n"
         "    # modelo sepa qué está practicando (sumar, restar...).\n"
         "    via = \"ollama\"\n"
         "    if responder is None and usar_enrutador:\n"
         "        # Pieza 18: práctica enrutada (solo en el venv de WSL,\n"
         "        # que es donde viven torch y la GPU). Si el tema no tiene\n"
         "        # adaptador, no se cae a Ollama: se para y se dice claro.\n"
         "        from enrutador import AdaptadorRoto, Enrutador, SinAdaptador\n"
         "        try:\n"
         "            enrutador = Enrutador(carpeta=CARPETA)\n"
         "            clave = enrutador.preparar(tema)\n"
         "            responder = enrutador.respondedor_para(tema)\n"
         "            via = f\"enrutado:{clave}\"\n"
         "        except (SinAdaptador, AdaptadorRoto) as error:\n"
         "            return {\"tema\": tema, \"bien\": 0, \"mal\": 0, \"racha\": 0,\n"
         "                    \"error\": str(error)}\n"
         "    if responder is None:\n"
         "        responder = lambda pregunta, pista=\"\": _responder_con_ollama(\n"
         "            pregunta, tema, pista)"),
        "aprender_solo: respondedor enrutado optativo")
    _editar(
        solo,
        ("    resultado = {\"tema\": tema, \"bien\": bien, \"mal\": mal,\n"
         "                 \"racha\": racha, \"racha_maxima\": racha,\n"
         "                 \"lecciones\": lecciones,\n"
         "                 \"ejercicios\": ejercicios_hechos}"),
        ("    resultado = {\"tema\": tema, \"bien\": bien, \"mal\": mal,\n"
         "                 \"racha\": racha, \"racha_maxima\": racha,\n"
         "                 \"lecciones\": lecciones, \"responder\": via,\n"
         "                 \"ejercicios\": ejercicios_hechos}"),
        "aprender_solo: registra la vía en el resultado")

    nuevo = CARPETA / "aprender_nuevo.py"
    _editar(
        nuevo,
        ("def practicar(tema: str, meta: int = META, responder=None,\n"
         "              modelo: str = MODELO_OLLAMA) -> dict:"),
        ("def practicar(tema: str, meta: int = META, responder=None,\n"
         "              modelo: str = MODELO_OLLAMA,\n"
         "              usar_enrutador: bool = False) -> dict:"),
        "practicar: firma con usar_enrutador")
    _editar(
        nuevo,
        ("    Un fallo reinicia la racha a 0. El repaso vuelve a intentar lo\n"
         "    fallado con su pista. Cada fallo queda como episodio verificado.\n"
         "    Al llegar a la meta, se duerme a consolidar; el certificado solo\n"
         "    se emite con meta 20, la regla de verdad, y solo si respondió\n"
         "    el modelo del bebé.\n"
         "    \"\"\""),
        ("    Un fallo reinicia la racha a 0. El repaso vuelve a intentar lo\n"
         "    fallado con su pista. Cada fallo queda como episodio verificado.\n"
         "    Al llegar a la meta, se duerme a consolidar; el certificado solo\n"
         "    se emite con meta 20, la regla de verdad, y solo si respondió\n"
         "    el modelo del bebé.\n"
         "    Con `usar_enrutador=True` (pieza 18, solo en el venv de WSL) la\n"
         "    práctica usa el adaptador dedicado del tema; el adaptador\n"
         "    dedicado ES el bebé (su propio cuaderno), así que certifica\n"
         "    igual que por Ollama y se registra como `enrutado:<tema>`.\n"
         "    \"\"\""),
        "practicar: docstring")
    _editar(
        nuevo,
        ("    if responder is None:\n"
         "        responder = lambda p, pista=\"\": responder_ollama_http(\n"
         "            p, tema, pista, modelo=modelo)"),
        ("    if responder is None and usar_enrutador:\n"
         "        # Pieza 18: práctica enrutada (venv de WSL). Sin adaptador\n"
         "        # para el tema, no se cae a Ollama: se para y se dice claro.\n"
         "        from enrutador import AdaptadorRoto, Enrutador, SinAdaptador\n"
         "        try:\n"
         "            enrutador = Enrutador(carpeta=CARPETA)\n"
         "            clave = enrutador.preparar(tema)\n"
         "            responder = enrutador.respondedor_para(tema)\n"
         "            modelo = f\"enrutado:{clave}\"\n"
         "        except (SinAdaptador, AdaptadorRoto) as error:\n"
         "            return {\"tema\": tema, \"bien\": 0, \"mal\": 0, \"racha\": 0,\n"
         "                    \"lecciones\": 0, \"maestros\": [], \"error\": str(error),\n"
         "                    \"notas\": []}\n"
         "    if responder is None:\n"
         "        responder = lambda p, pista=\"\": responder_ollama_http(\n"
         "            p, tema, pista, modelo=modelo)"),
        "practicar: respondedor enrutado optativo")
    _editar(
        nuevo,
        ("        if meta >= META and modelo == MODELO_OLLAMA:\n"
         "            certificado = emitir_certificado("),
        ("        # El adaptador dedicado ES el bebé (su propio cuaderno).\n"
         "        es_bebe = (modelo == MODELO_OLLAMA\n"
         "                   or modelo.startswith(\"enrutado:\"))\n"
         "        if meta >= META and es_bebe:\n"
         "            certificado = emitir_certificado("),
        "practicar: el enrutado también certifica")
    _editar(
        nuevo,
        ("def aprender_nuevo(tema: str = None, meta: int = META,\n"
         "                   modelo: str = MODELO_OLLAMA) -> dict:"),
        ("def aprender_nuevo(tema: str = None, meta: int = META,\n"
         "                   modelo: str = MODELO_OLLAMA,\n"
         "                   usar_enrutador: bool = False) -> dict:"),
        "aprender_nuevo: firma con usar_enrutador")
    _editar(
        nuevo,
        ("    `modelo` es el modelo que practica a mano: por defecto el del\n"
         "    bebé. Si se pasa otro (por ejemplo, el base para una prueba),\n"
         "    queda registrado y NO se emite certificado: el certificado solo\n"
         "    vale si practicó el bebé. El examen base siempre mide al bebé,\n"
         "    salvo que se pase otro modelo para comparar.\n"),
        ("    `modelo` es el modelo que practica a mano: por defecto el del\n"
         "    bebé. Si se pasa otro (por ejemplo, el base para una prueba),\n"
         "    queda registrado y NO se emite certificado: el certificado solo\n"
         "    vale si practicó el bebé. El examen base siempre mide al bebé,\n"
         "    salvo que se pase otro modelo para comparar.\n"
         "    Con `usar_enrutador=True` la práctica usa el adaptador dedicado\n"
         "    del tema (pieza 18); eso también es el bebé, así que certifica.\n"),
        "aprender_nuevo: docstring")
    _editar(
        nuevo,
        "    practica = practicar(tema, meta=meta, modelo=modelo)\n",
        ("    practica = practicar(tema, meta=meta, modelo=modelo,\n"
         "                         usar_enrutador=usar_enrutador)\n"),
        "aprender_nuevo: pasa el flag a practicar")
    _editar(
        nuevo,
        ("    estado = {\"tema\": tema, \"meta\": meta, \"fecha\": _ahora(),\n"
         "              \"modelo_practica\": modelo,\n"),
        ("    estado = {\"tema\": tema, \"meta\": meta, \"fecha\": _ahora(),\n"
         "              \"modelo_practica\": practica.get(\"modelo_practica\",\n"
         "                                              modelo),\n"),
        "aprender_nuevo: registra lo que practicó de verdad")
    _editar(
        nuevo,
        ("    if meta >= META and modelo == MODELO_OLLAMA:\n"
         "        perfil = memoria.leer_perfil(\"yo\") or {}"),
        ("    modelo_practica = practica.get(\"modelo_practica\", modelo)\n"
         "    es_bebe = (modelo_practica == MODELO_OLLAMA\n"
         "               or str(modelo_practica).startswith(\"enrutado:\"))\n"
         "    if meta >= META and es_bebe:\n"
         "        perfil = memoria.leer_perfil(\"yo\") or {}"),
        "aprender_nuevo: sabe_hacer también con enrutado")
    print("Parche aplicado: aprender_solo.py y aprender_nuevo.py.")


if __name__ == "__main__":
    main()
