# Fusionar los LoRAs de suma y resta dentro del modelo base
# — Pieza 16c (2026-12-07)
#
# POR QUÉ EXISTE:
#   El LoRA de resta con EOS pasó el examen (49/50, mínimo
#   45) y Rubén lo aceptó como mamá lo dejó pasar. Ahora
#   hay que juntarlo con el LoRA de suma (50/50) en un solo
#   modelo, para que Estrella sume Y reste dentro de su
#   propio modelo, sin calculadora.
#
# CÓMO:
#   Se carga el modelo base en bf16 en CPU, se le pone el
#   LoRA de suma y se fusiona, y encima del resultado se
#   pone el LoRA de resta y se fusiona otra vez. Los dos
#   adaptadores vienen del mismo modelo base (Qwen3-4B,
#   r=8), así que se pueden sumar en cadena.
#
# DISCO:
#   Todo el trabajo pesado va al disco D:, que tiene 272 GB
#   libres. El C: solo tiene 12 GB y la fusión (7,6 GB) más
#   el GGUF (4,3 GB) no caben ahí con holgura. La base y los
#   adaptadores se leen del C:, no se mueven.
#
# PASOS (en WSL2):
#   .venv-entrenar/bin/python fusionar_suma_resta.py
#   .venv-entrenar/bin/python llama.cpp/convert_hf_to_gguf.py \
#       /mnt/d/Lira\ 2.0/modelo_fusionado_suma_resta \
#       --outfile /mnt/d/Lira\ 2.0/estrella-suma-resta.gguf \
#       --outtype q8_0
#   (en PowerShell) ollama create estrella-suma-resta \
#       -f Modelfile_estrella_suma_resta
#   Pruebas: 427+751=1178 y 2804-332=2472.

import sys
from pathlib import Path

CARPETA = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
BASE = CARPETA / "modelo_base_Qwen3-4B"
ADAPTADOR_SUMA = CARPETA / "lora_suma"
ADAPTADOR_RESTA = CARPETA / "lora_resta"
FUSIONADO = Path("/mnt/d/Lira 2.0/modelo_fusionado_suma_resta")


def fusionar() -> dict:
    """Mezcla suma y resta dentro del modelo base y lo guarda."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    for nombre, ruta in (("suma", ADAPTADOR_SUMA),
                         ("resta", ADAPTADOR_RESTA),
                         ("base", BASE)):
        if not ruta.exists():
            raise FileNotFoundError(f"No está {nombre} en {ruta}.")
    if FUSIONADO.exists():
        print(f"Ya existe {FUSIONADO}: no se vuelve a fusionar. "
              "Bórralo a mano si quieres rehacerlo.")
        return {"fusionado_en": str(FUSIONADO),
                "nota": "Ya existía, no se re-fusionó."}

    print("Cargando el modelo base en bf16 (CPU)...", flush=True)
    modelo = AutoModelForCausalLM.from_pretrained(
        str(BASE), torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True)
    print("Poniendo el LoRA de suma y fusionando...", flush=True)
    modelo = PeftModel.from_pretrained(modelo, str(ADAPTADOR_SUMA))
    modelo = modelo.merge_and_unload()
    print("Poniendo el LoRA de resta y fusionando...", flush=True)
    modelo = PeftModel.from_pretrained(modelo, str(ADAPTADOR_RESTA))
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
          "/mnt/d/Lira\\ 2.0/modelo_fusionado_suma_resta "
          "--outfile /mnt/d/Lira\\ 2.0/estrella-suma-resta.gguf "
          "--outtype q8_0", flush=True)
    return {"fusionado_en": str(FUSIONADO),
            "nota": ("Suma y resta fusionadas dentro del modelo "
                     "base. Falta convertir a GGUF y crear el "
                     "modelo en Ollama.")}


if __name__ == "__main__":
    resultado = fusionar()
    print(f"Fusionado en: {resultado['fusionado_en']}")
