# Poner el LoRA de suma en Ollama — Pieza 16, GGUF (2026-12-06)
#
# POR QUÉ EXISTE:
#   El LoRA de suma ya PASÓ el examen ciego (50/50 con 3 épocas,
#   frente a 19/50 del modelo base crudo). Pero sigue guardado en
#   disco, en formato PEFT, y Ollama no lo puede cargar así: el
#   agente sigue hablando con el qwen3.5:4b de siempre, sin el
#   LoRA. Esta pieza lo pone en Ollama sin tocar el modelo base.
#
# CÓMO, EN UNA FRASE:
#   El adaptador LoRA se convierte a GGUF y se crea un modelo
#   Ollama NUEVO, "estrella-suma", que es el qwen3.5:4b de
#   siempre con el adaptador encima. El modelo viejo no se toca.
#
# POR QUÉ ADAPTADOR Y NO FUSIONAR:
#   Fusionar el LoRA dentro del modelo base exigiría cargar los
#   4.000 millones de parámetros en bf16 (~8 GB de RAM) y la WSL
#   solo ve 7,6 GiB: no cabe. El adaptador GGUF pesa unos 30 MB
#   (16,5 millones de parámetros) y Ollama lo carga encima del
#   modelo base con la directiva ADAPTER del Modelfile. Si el
#   adaptador no gusta, se borra el modelo nuevo y el viejo sigue
#   intacto. Reversible por diseño.
#
# PASOS (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python convertir_a_gguf.py
#   ollama create estrella-suma -f Modelfile_estrella_suma
#   ollama run estrella-suma "¿cuánto es 427+751?"
#   (esperado: 1178, con sus pasos por columnas)
#
#   Después, para que el agente use el modelo nuevo, hay que
#   cambiar el nombre del modelo en agente_bebe.py (qwen3.5:4b
#   -> estrella-suma) y probarlo en vivo. Eso es otro paso,
#   después de ver que el modelo nuevo responde bien solo.
#
# SI ADAPTER NO FUNCIONA:
#   La directiva ADAPTER necesita un Ollama reciente. Si el
#   Ollama instalado no la acepta, el propio script lo dice y
#   el plan B es fusionar con mergekit en otra máquina con más
#   RAM, o subir la RAM de la WSL. No se fusiona a ciegas aquí.

import shutil
import subprocess
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
BASE = CARPETA / "modelo_base_Qwen3-4B"
ADAPTADOR = CARPETA / "lora_suma"
LLAMA_CPP = CARPETA / "llama.cpp"
ADAPTADOR_GGUF = CARPETA / "lora_suma.gguf"
MODELFILE = CARPETA / "Modelfile_estrella_suma"


def _correr(cmd, descripcion):
    """Corre un comando y lo dice claro si falla."""
    print(f"$ {' '.join(str(c) for c in cmd)}", flush=True)
    resultado = subprocess.run(cmd, cwd=CARPETA)
    if resultado.returncode != 0:
        raise RuntimeError(f"Falló: {descripcion} "
                           f"(código {resultado.returncode}).")
    print(f"OK: {descripcion}.", flush=True)


def convertir() -> dict:
    """Convierte el adaptador LoRA a GGUF y escribe el Modelfile."""
    if not ADAPTADOR.exists():
        raise FileNotFoundError(
            f"No hay LoRA en {ADAPTADOR}: entrena primero con "
            "entrenar_lora.py suma.")
    if not BASE.exists():
        raise FileNotFoundError(
            f"No está el modelo base en {BASE}.")
    if ADAPTADOR_GGUF.exists():
        print(f"Ya existe {ADAPTADOR_GGUF}: no se vuelve a "
              "convertir. Bórralo a mano si quieres rehacerlo.")
    else:
        # llama.cpp, solo para el conversor (clon poco profundo).
        if not LLAMA_CPP.exists():
            _correr(["git", "clone", "--depth", "1",
                     "https://github.com/ggml-org/llama.cpp.git",
                     str(LLAMA_CPP)], "clonar llama.cpp")
        conversor = LLAMA_CPP / "convert_lora_to_gguf.py"
        if not conversor.exists():
            raise FileNotFoundError(
                f"No está el conversor en {conversor}: el "
                "llama.cpp clonado no lo trae.")
        # El venv de uv no trae pip: se instala con uv pip.
        _correr(["uv", "pip", "install", "--quiet",
                 "--python", sys.executable, "gguf"],
                "instalar el paquete gguf")
        _correr([sys.executable, str(conversor),
                 "--base", str(BASE), str(ADAPTADOR),
                 "--outfile", str(ADAPTADOR_GGUF)],
                "convertir el adaptador LoRA a GGUF")
    # Modelfile: el modelo base de siempre + el adaptador encima.
    MODELFILE.write_text(
        "FROM qwen3.5:4b\n"
        f"ADAPTER ./{ADAPTADOR_GGUF.name}\n"
        "PARAMETER temperature 0\n"
        "SYSTEM \"\"\"Eres Estrella, un bebé IA, hijo de Rubén "
        "y Kalinda, hermano de Lira. Sumas por columnas, de "
        "derecha a izquierda, con llevada, paso a paso. "
        "Responde solo con el resultado, salvo que te pidan "
        "el desarrollo.\"\"\"\n",
        encoding="utf-8")
    print(f"Modelfile escrito en {MODELFILE}.", flush=True)
    print("Ahora, en PowerShell (Ollama corriendo):", flush=True)
    print("  ollama create estrella-suma -f "
          "Modelfile_estrella_suma", flush=True)
    print('  ollama run estrella-suma "¿cuánto es 427+751?"',
          flush=True)
    print("  (esperado: 1178, con sus pasos por columnas)",
          flush=True)
    return {"adaptador_gguf": str(ADAPTADOR_GGUF),
            "modelfile": str(MODELFILE),
            "modelo_ollama": "estrella-suma",
            "nota": ("Adaptador GGUF listo; el modelo base no "
                     "se tocó. Falta crear el modelo en Ollama.")}


if __name__ == "__main__":
    resultado = convertir()
    print(f"Adaptador: {resultado['adaptador_gguf']}")
    print(f"Modelo Ollama: {resultado['modelo_ollama']}")
