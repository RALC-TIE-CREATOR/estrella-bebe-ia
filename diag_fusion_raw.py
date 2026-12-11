"""Diagnóstico 5: ¿el modelo fusionado crudo (HF, sin Ollama) responde?
Si el crudo responde y Ollama no, el problema está en GGUF/Ollama.
Si el crudo tampoco responde, el problema está en la fusión."""
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
FUSIONADO = Path("/mnt/d/Lira 2.0/modelo_fusionado_suma_resta_signos_multiplicar")


def main():
    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)
    print("Cargando tokenizer y modelo fusionado en 4-bit...", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(str(FUSIONADO))
    config_4bit = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
    modelo = AutoModelForCausalLM.from_pretrained(
        str(FUSIONADO), quantization_config=config_4bit, device_map="cuda")
    modelo.eval()
    print("Modelo cargado.", flush=True)

    def responder(texto: str) -> str:
        ids = tokenizer(texto, return_tensors="pt").to("cuda")
        with torch.no_grad():
            salida = modelo.generate(
                **ids, max_new_tokens=256, do_sample=False,
                pad_token_id=tokenizer.eos_token_id, use_cache=True)
        return tokenizer.decode(
            salida[0][ids["input_ids"].shape[1]:],
            skip_special_tokens=True).strip()

    for texto in ["¿cuánto es 27x15?",
                  "¿cuánto es 427+751?",
                  "¿cuánto es 61/8 con resto?",
                  "Hola, ¿cómo te llamas?"]:
        print(f"PREGUNTA: {texto}", flush=True)
        print(f"RESPUESTA: {responder(texto)!r}", flush=True)


if __name__ == "__main__":
    main()
