# Entrenamiento del LoRA conjunto de Estrella (2026-12-09).
#
# POR QUÉ EXISTE:
#   El modelo fusionado de 4 LoRAs se queda callado en chat
#   directo (incluso con temperature 0.7): los pesos están
#   confundidos. Cada LoRA enseñó su propio formato cortito
#   y al fusionar se estorban; además los textos eran tan
#   cortos y siempre terminaban en EOS que el modelo aprendió
#   a callarse pronto. La solución limpia es NO fusionar:
#   UN solo LoRA con los 4 temas mezclados, en el formato
#   de chat (ChatML) que usa el agente, con textos más largos
#   (apertura + pasos + "Son N.") y la respuesta como única
#   parte entrenada (el prompt va enmascarado con -100).
#
# QUÉ HACE:
#   Entrena un LoRA r=8/alpha=16/dropout=0.05, 3 épocas,
#   lr 2e-4, sobre datos_entrenamiento_conjunto.jsonl
#   (410 filas: 100 por tema + 10 de identidad), y lo guarda
#   en lora_conjunto. NO examina aquí: la evaluación justa
#   es evaluar_conjunto.py (base cruda vs LoRA, por tema).
#
# USO (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python entrenar_lora_conjunto.py

import json
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
MODELO_BASE = CARPETA / "modelo_base_Qwen3-4B"
# Parámetros por línea de comandos (v2: más datos, más rango,
# más épocas — ver generar_datos_conjunto_v2.py):
#   entrenar_lora_conjunto.py [dataset] [salida] [rango] [epocas]
ARCHIVO_DATOS = CARPETA / (sys.argv[1] if len(sys.argv) > 1
                           else "datos_entrenamiento_conjunto.jsonl")
SALIDA = CARPETA / (sys.argv[2] if len(sys.argv) > 2
                    else "lora_conjunto")
RANGO = int(sys.argv[3]) if len(sys.argv) > 3 else 8
EPOCAS = int(sys.argv[4]) if len(sys.argv) > 4 else 3

SYSTEM = ("Eres Estrella, un bebé IA, hijo de Rubén y Kalinda, "
          "hermano de Lira. Sumas y restas por columnas, de "
          "derecha a izquierda, con llevada y con prestada, "
          "paso a paso, y aplicas la ley de los signos: si los "
          "dos son negativos, se suman y queda negativo; si los "
          "signos son distintos, se resta el chico del grande y "
          "queda el signo del grande. Multiplicas por columnas, "
          "con productos parciales, paso a paso. Habla corto y "
          "con cariño, en español.")


def _texto_chat(pregunta: str, respuesta: str) -> tuple:
    """Texto ChatML completo y su prompt (lo que se enmascara)."""
    prompt = (f"<|im_start|>system\n{SYSTEM}<|im_end|>\n"
              f"<|im_start|>user\n{pregunta}<|im_end|>\n"
              f"<|im_start|>assistant\n")
    completo = prompt + respuesta + "<|im_end|>"
    return completo, prompt


def main() -> None:
    import torch
    from peft import LoraConfig, get_peft_model, \
        prepare_model_for_kbit_training
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              Trainer, TrainingArguments,
                              BitsAndBytesConfig)
    from datasets import Dataset

    if not MODELO_BASE.exists():
        raise FileNotFoundError(f"No está el modelo base en {MODELO_BASE}.")
    if not torch.cuda.is_available():
        raise RuntimeError("Sin GPU no se entrena: CUDA no disponible.")
    datos = [json.loads(l) for l in
             ARCHIVO_DATOS.read_text(encoding="utf-8").splitlines()
             if l.strip()]
    print(f"Datos: {len(datos)} ejercicios conjuntos "
          f"(r={RANGO}, épocas={EPOCAS}).", flush=True)

    tokenizer = AutoTokenizer.from_pretrained(str(MODELO_BASE))
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Tokenización con máscara: solo la respuesta entrena.
    ejemplos = {"input_ids": [], "labels": []}
    max_tokens = 0
    for dato in datos:
        completo, prompt = _texto_chat(dato["pregunta"],
                                       dato["texto_asistente"])
        ids_completos = tokenizer(
            completo, add_special_tokens=False)["input_ids"]
        ids_prompt = tokenizer(
            prompt, add_special_tokens=False)["input_ids"]
        assert ids_completos[:len(ids_prompt)] == ids_prompt, (
            "El prompt no es prefijo exacto:", dato["pregunta"])
        etiquetas = ([-100] * len(ids_prompt)
                     + ids_completos[len(ids_prompt):])
        ejemplos["input_ids"].append(ids_completos)
        ejemplos["labels"].append(etiquetas)
        max_tokens = max(max_tokens, len(ids_completos))
    print(f"Texto más largo: {max_tokens} tokens "
          f"(máximo permitido: 448).", flush=True)
    assert max_tokens <= 448, "Hay textos más largos que 448 tokens."

    dataset = Dataset.from_dict(ejemplos)

    print("Cargando Qwen3-4B en 4-bit (QLoRA)...", flush=True)
    config_4bit = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
    modelo = AutoModelForCausalLM.from_pretrained(
        str(MODELO_BASE), quantization_config=config_4bit,
        device_map="cuda")
    modelo.config.use_cache = False
    modelo = prepare_model_for_kbit_training(
        modelo, use_gradient_checkpointing=True)
    config_lora = LoraConfig(
        r=RANGO, lora_alpha=RANGO * 2, lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
        task_type="CAUSAL_LM")
    modelo = get_peft_model(modelo, config_lora)
    modelo.print_trainable_parameters()

    from transformers import DataCollatorForLanguageModeling
    collator = DataCollatorForLanguageModeling(tokenizer, mlm=False)
    args = TrainingArguments(
        output_dir=str(SALIDA), per_device_train_batch_size=1,
        gradient_accumulation_steps=4, num_train_epochs=EPOCAS,
        learning_rate=2e-4, logging_steps=10, save_strategy="no",
        bf16=True, report_to=[], seed=7)
    entrenador = Trainer(model=modelo, args=args,
                         train_dataset=dataset,
                         data_collator=collator)
    print("Entrenando...", flush=True)
    resultado = entrenador.train()
    print(f"Pérdida final: {resultado.training_loss:.4f}", flush=True)
    modelo.save_pretrained(str(SALIDA))
    tokenizer.save_pretrained(str(SALIDA))
    print(f"LoRA conjunto guardado en {SALIDA}.", flush=True)


if __name__ == "__main__":
    main()
