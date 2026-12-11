# Fusionar el LoRA de suma dentro del modelo base — Pieza 16b (2026-12-06)
#
# POR QUÉ EXISTE:
#   Ollama ya no acepta adaptadores LoRA sueltos ("LoRA adapters
#   are no longer supported"): la directiva ADAPTER del Modelfile
#   está muerta. El plan B es fusionar el LoRA dentro del modelo
#   base y crear un modelo Ollama COMPLETO con los pesos ya
#   mezclados. El modelo base original no se toca: la fusión se
#   guarda en una carpeta nueva, modelo_fusionado_suma.
#
# MEMORIA:
#   La fusión carga el modelo base en bf16 en CPU (~8 GB). La
#   WSL ve 7,6 GiB de RAM + 2 GiB de swap: cabe, pero tira de
#   swap y tarda. Si se muere por memoria, el arreglo es subir
#   la RAM de la WSL en .wslconfig (lado Windows) y reintentar.
#
# PASOS (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python fusionar_lora.py
#   .venv-entrenar/bin/python llama.cpp/convert_hf_to_gguf.py \
#       modelo_fusionado_suma --outfile estrella-suma.gguf \
#       --outtype q4_k_m
#   (en PowerShell) ollama create estrella-suma -f Modelfile_estrella_suma
#   ollama run estrella-suma "¿cuánto es 427+751?"
#   (esperado: 1178, con sus pasos por columnas)

import sys
from pathlib import Path

CARPETA = Path(__file__).parent
BASE = CARPETA / "modelo_base_Qwen3-4B"
ADAPTADOR = CARPETA / "lora_suma"
FUSIONADO = CARPETA / "modelo_fusionado_suma"


def fusionar() -> dict:
    """Mezcla el LoRA dentro del modelo base y lo guarda."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not ADAPTADOR.exists():
        raise FileNotFoundError(
            f"No hay LoRA en {ADAPTADOR}: entrena primero.")
    if not BASE.exists():
        raise FileNotFoundError(
            f"No está el modelo base en {BASE}.")
    if FUSIONADO.exists():
        print(f"Ya existe {FUSIONADO}: no se vuelve a fusionar. "
              "Bórralo a mano si quieres rehacerlo.")
        return {"fusionado_en": str(FUSIONADO),
                "nota": "Ya existía, no se re-fusionó."}

    print("Cargando el modelo base en bf16 (CPU)...", flush=True)
    base = AutoModelForCausalLM.from_pretrained(
        str(BASE), torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True)
    print("Cargando el LoRA encima...", flush=True)
    modelo = PeftModel.from_pretrained(base, str(ADAPTADOR))
    print("Fusionando (mezclando los pesos)...", flush=True)
    modelo = modelo.merge_and_unload()
    print(f"Guardando el modelo fusionado en {FUSIONADO}...",
          flush=True)
    modelo.save_pretrained(str(FUSIONADO))
    tokenizer = AutoTokenizer.from_pretrained(str(BASE))
    tokenizer.save_pretrained(str(FUSIONADO))
    print("Modelo fusionado guardado.", flush=True)
    print("Ahora conviértelo a GGUF:", flush=True)
    print("  .venv-entrenar/bin/python llama.cpp/"
          "convert_hf_to_gguf.py modelo_fusionado_suma "
          "--outfile estrella-suma.gguf --outtype q4_k_m",
          flush=True)
    return {"fusionado_en": str(FUSIONADO),
            "nota": ("LoRA fusionado dentro del modelo base. "
                     "Falta convertir a GGUF y crear el modelo "
                     "en Ollama.")}


if __name__ == "__main__":
    resultado = fusionar()
    print(f"Fusionado en: {resultado['fusionado_en']}")
