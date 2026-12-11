# Fusionar los LoRAs de suma, resta, signos y multiplicación
# dentro del modelo base — Pieza 16e (2026-12-09, con Rubén)
#
# POR QUÉ EXISTE:
#   El LoRA de multiplicación pasó el examen justo (47/50,
#   mínimo 45; base cruda 4/50) y Rubén lo aceptó. Ahora hay
#   que juntarlo con suma (50/50), resta (49/50) y signos
#   (49/50) en un solo modelo, para que Estrella sume, reste,
#   use la ley de los signos y multiplique por columnas dentro
#   de su propio modelo.
#
# CÓMO:
#   Se carga el modelo base en bf16 en CPU, se le pone el
#   LoRA de suma y se fusiona, encima el de resta y se
#   fusiona, encima el de signos y se fusiona, y encima el
#   de multiplicación y se fusiona. Los cuatro adaptadores
#   vienen del mismo modelo base (Qwen3-4B, r=8), así que se
#   pueden sumar en cadena.
#
# DISCO:
#   Todo el trabajo pesado va al disco D: (239 GB libres). El
#   C: tiene 11 GB y la fusión (7,6 GB) más el GGUF (4,3 GB)
#   no caben ahí con holgura. La base y los adaptadores se
#   leen del C:, no se mueven. La música no se toca.
#
# PASOS (en WSL2):
#   .venv-entrenar/bin/python fusionar_suma_resta_signos_multiplicar.py
#   .venv-entrenar/bin/python llama.cpp/convert_hf_to_gguf.py \
#       /mnt/d/Lira\ 2.0/modelo_fusionado_suma_resta_signos_multiplicar \
#       --outfile /mnt/d/Lira\ 2.0/estrella-suma-resta-signos-multiplicar.gguf \
#       --outtype q8_0
#   (en PowerShell, desde D:\Lira 2.0) ollama create estrella-suma-resta-signos-multiplicar \
#       -f Modelfile_estrella_suma_resta_signos_multiplicar
#   Pruebas: 427+751=1178, 2804-332=2472, -38-17=-55, 27x15=405.

from pathlib import Path

CARPETA = Path("/mnt/c/Users/ralc0/OneDrive/Documentos/Lira 2.0")
BASE = CARPETA / "modelo_base_Qwen3-4B"
ADAPTADOR_SUMA = CARPETA / "lora_suma"
ADAPTADOR_RESTA = CARPETA / "lora_resta"
ADAPTADOR_SIGNOS = CARPETA / "lora_signos"
ADAPTADOR_MULTIPLICAR = CARPETA / "lora_multiplicar"
FUSIONADO = Path("/mnt/d/Lira 2.0/modelo_fusionado_suma_resta_signos_multiplicar")


def fusionar() -> dict:
    """Mezcla suma, resta, signos y multiplicación dentro del
    modelo base."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    for nombre, ruta in (( "suma", ADAPTADOR_SUMA),
                         ("resta", ADAPTADOR_RESTA),
                         ("signos", ADAPTADOR_SIGNOS),
                         ("multiplicar", ADAPTADOR_MULTIPLICAR),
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
    for nombre, ruta in (( "suma", ADAPTADOR_SUMA),
                         ("resta", ADAPTADOR_RESTA),
                         ("signos", ADAPTADOR_SIGNOS),
                         ("multiplicar", ADAPTADOR_MULTIPLICAR)):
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
          "/mnt/d/Lira\\ 2.0/modelo_fusionado_suma_resta_signos_multiplicar "
          "--outfile /mnt/d/Lira\\ 2.0/estrella-suma-resta-signos-multiplicar.gguf "
          "--outtype q8_0", flush=True)
    return {"fusionado_en": str(FUSIONADO),
            "nota": ("Suma, resta, signos y multiplicación "
                     "fusionadas dentro del modelo base. Falta "
                     "convertir a GGUF y crear el modelo en Ollama.")}


if __name__ == "__main__":
    resultado = fusionar()
    print(f"Fusionado en: {resultado['fusionado_en']}")
