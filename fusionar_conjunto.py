# Fusionar el LoRA conjunto dentro del modelo base (2026-12-09).
#
# POR QUÉ:
#   Ollama no acepta adaptadores LoRA sueltos. Para usar el
#   LoRA conjunto en el agente hay que mezclarlo dentro del
#   modelo base y crear un modelo Ollama completo.
#   El modelo base original no se toca. La salida va a D:
#   (trabajo pesado en D:, como siempre).
#
# PASOS (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python fusionar_conjunto.py
#   .venv-entrenar/bin/python llama.cpp/convert_hf_to_gguf.py \
#       "/mnt/d/Lira 2.0/modelo_fusionado_conjunto" \
#       --outfile "/mnt/d/Lira 2.0/estrella-conjunto-v1.gguf" \
#       --outtype q8_0
#   (en PowerShell, desde D:\Lira 2.0)
#   ollama create estrella-conjunto-v1 -f Modelfile_estrella_conjunto_v1

import sys
from pathlib import Path

CARPETA = Path(__file__).parent
BASE = CARPETA / "modelo_base_Qwen3-4B"
# Uso: fusionar_conjunto.py [carpeta_lora] [carpeta_fusionado]
ADAPTADOR = CARPETA / (sys.argv[1] if len(sys.argv) > 1
                       else "lora_conjunto")
FUSIONADO = Path(sys.argv[2] if len(sys.argv) > 2
                 else "/mnt/d/Lira 2.0/modelo_fusionado_conjunto")


def fusionar() -> dict:
    """Mezcla el LoRA conjunto dentro del modelo base."""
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
    print("Cargando el LoRA conjunto encima...", flush=True)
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
          "convert_hf_to_gguf.py "
          f"\"{FUSIONADO}\" "
          "--outfile \"/mnt/d/Lira 2.0/estrella-conjunto-v1.gguf\" "
          "--outtype q8_0", flush=True)
    return {"fusionado_en": str(FUSIONADO),
            "nota": ("LoRA conjunto fusionado dentro del modelo "
                     "base. Falta convertir a GGUF y crear el "
                     "modelo en Ollama.")}


if __name__ == "__main__":
    resultado = fusionar()
    print(f"Fusionado en: {resultado['fusionado_en']}")
