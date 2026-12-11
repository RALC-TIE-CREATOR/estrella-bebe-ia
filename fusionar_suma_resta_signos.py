# Fusionar los LoRAs de suma, resta y signos dentro del modelo
# base — Pieza 16d (2026-12-08)
#
# POR QUÉ EXISTE:
#   El LoRA de signos pasó el examen (49/50, mínimo 45; base
#   cruda 11/50) y Rubén lo aceptó como se hizo con resta.
#   Ahora hay que juntarlo con suma (50/50) y resta (49/50)
#   en un solo modelo, para que Estrella sume, reste y use la
#   ley de los signos dentro de su propio modelo.
#
# CÓMO:
#   Se carga el modelo base en bf16 en CPU, se le pone el
#   LoRA de suma y se fusiona, encima el de resta y se
#   fusiona, y encima el de signos y se fusiona. Los tres
#   adaptadores vienen del mismo modelo base (Qwen3-4B, r=8),
#   así que se pueden sumar en cadena.
#
# DISCO:
#   Todo el trabajo pesado va al disco D: (251 GB libres). El
#   C: tiene 17 GB y la fusión (7,6 GB) más el GGUF (4,3 GB)
#   no caben ahí con holgura. La base y los adaptadores se
#   leen del C:, no se mueven. La música no se toca.
#
# PASOS (en WSL2):
#   .venv-entrenar/bin/python fusionar_suma_resta_signos.py
#   .venv-entrenar/bin/python llama.cpp/convert_hf_to_gguf.py \
#       /mnt/d/Lira\ 2.0/modelo_fusionado_suma_resta_signos \
#       --outfile /mnt/d/Lira\ 2.0/estrella-suma-resta-signos.gguf \
#       --outtype q8_0
#   (en PowerShell) ollama create estrella-suma-resta-signos \
#       -f Modelfile_estrella_suma_resta_signos
#   Pruebas: 427+751=1178, 2804-332=2472, -38-17=-55.

from pathlib import Path

CARPETA = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
BASE = CARPETA / "modelo_base_Qwen3-4B"
ADAPTADOR_SUMA = CARPETA / "lora_suma"
ADAPTADOR_RESTA = CARPETA / "lora_resta"
ADAPTADOR_SIGNOS = CARPETA / "lora_signos"
FUSIONADO = Path("/mnt/d/Lira 2.0/modelo_fusionado_suma_resta_signos")


def fusionar() -> dict:
    """Mezcla suma, resta y signos dentro del modelo base."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    for nombre, ruta in (("suma", ADAPTADOR_SUMA),
                         ("resta", ADAPTADOR_RESTA),
                         ("signos", ADAPTADOR_SIGNOS),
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
    for nombre, ruta in (("suma", ADAPTADOR_SUMA),
                         ("resta", ADAPTADOR_RESTA),
                         ("signos", ADAPTADOR_SIGNOS)):
        print(f"Poniendo el LoRA de {nombre} y fusionando...",
              flush=True)
        modelo = PeftModel.from_pretrained(modelo, str(ruta))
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
          "/mnt/d/Lira\\ 2.0/modelo_fusionado_suma_resta_signos "
          "--outfile /mnt/d/Lira\\ 2.0/estrella-suma-resta-signos.gguf "
          "--outtype q8_0", flush=True)
    return {"fusionado_en": str(FUSIONADO),
            "nota": ("Suma, resta y signos fusionadas dentro del "
                     "modelo base. Falta convertir a GGUF y crear "
                     "el modelo en Ollama.")}


if __name__ == "__main__":
    resultado = fusionar()
    print(f"Fusionado en: {resultado['fusionado_en']}")
