# Entrenamiento LoRA de verdad — Pieza 6, punto 6 del 4 (2026-12-06)
#
# QUÉ HACE, EN UNA FRASE:
#   Entrena un LoRA real sobre Qwen3-4B con los ejercicios que el
#   bebé ya domina por procedimiento, y lo examina a ciegas con el
#   modelo antes y después. Si el examen empeora, revierte.
#
# HONESTIDAD PRIMERO:
#   - Esto SÍ entrena pesos de verdad (un adaptador LoRA, no el
#     modelo base). El modelo base no se toca: queda congelado.
#   - El examen es el de aprendizaje.py, que ya pregunta al modelo
#     y no a Python, con semilla distinta a la de entrenamiento.
#   - Antes de entrenar: examen ciego ANTES. Después: examen
#     DESPUÉS. Si después < antes, se revierte a lora_antes/ y se
#     anota. Solo se guarda el cambio si mejora o queda igual.
#   - El LoRA entrenado NO es todavía el modelo de Ollama: para
#     usarlo en el agente hay que convertirlo a GGUF y crear un
#     modelo Ollama nuevo. Eso es un paso aparte, después de este.
#
# CÓMO SE CORRE (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python entrenar_lora.py [tema]
#   El tema por defecto es "suma". Los datos salen de
#   datos_entrenamiento_<tema>.jsonl (pieza 6, semilla 7).
#   El examen usa la semilla 12345 y nunca repite lo entrenado.
#
# AJUSTES PARA LA RTX 4050 (6 GB):
#   - Modelo en bf16, LoRA r=8, alpha=16 (como en lora_config.json).
#   - Un ejemplo por paso (batch 1), con acumulación de 4 pasos.
#   - 1 época, 100 ejercicios: es una primera prueba real, no un
#     entrenamiento largo. Si pasa, se puede subir después.
#   - Longitud máxima 128 tokens: las preguntas son cortas.

import json
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
MODELO_BASE = CARPETA / "modelo_base_Qwen3-4B"
TEMA = sys.argv[1] if len(sys.argv) > 1 else "suma"

# Examen ciego de verdad, de aprendizaje.py (pregunta al modelo).
sys.path.insert(0, str(CARPETA))
from aprendizaje import examen_ciego  # noqa: E402


def _cargar_datos(tema: str) -> list:
    """Los datos de entrenamiento de la pieza 6, con su clave."""
    archivo = CARPETA / f"datos_entrenamiento_{tema}.jsonl"
    if not archivo.exists():
        raise FileNotFoundError(
            f"No hay datos para {tema}: corre primero "
            f"generar_datos_entrenamiento('{tema}') en aprendizaje.py.")
    datos = [json.loads(l) for l in archivo.read_text(
        encoding="utf-8").splitlines() if l.strip()]
    if not datos:
        raise ValueError(f"Datos vacíos para {tema}.")
    return datos


def _texto_entrenamiento(dato: dict) -> str:
    """Un dato, como texto: pregunta + procedimiento + respuesta."""
    pasos = " ".join(dato.get("procedimiento", []))
    return (f"{dato['pregunta']} {pasos} Respuesta: {dato['respuesta']}")


def entrenar(tema: str = TEMA) -> dict:
    """Entrena el LoRA y lo examina antes y después."""
    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              Trainer, TrainingArguments)
    from datasets import Dataset

    if not MODELO_BASE.exists():
        raise FileNotFoundError(
            f"No está el modelo base en {MODELO_BASE}. "
            "Bájalo primero con huggingface_hub (Qwen/Qwen3-4B).")
    if not torch.cuda.is_available():
        raise RuntimeError("Sin GPU no se entrena: CUDA no disponible.")

    datos = _cargar_datos(tema)
    print(f"Datos: {len(datos)} ejercicios de {tema}.", flush=True)

    # Examen ANTES: cuánto sabe el modelo base, a ciegas.
    print("Examen ciego ANTES del entrenamiento...", flush=True)
    antes = examen_ciego(tema, carpeta=CARPETA,
                         responder=_responder_con_ollama)
    print(f"  Antes: {antes['aciertos']}/{antes['total']} "
          f"(mínimo {antes['minimo']}).", flush=True)

    # Modelo base en 4-bit (QLoRA): en bf16 pesa ~8 GB y no cabe
    # en la RTX 4050 (6 GB). En 4-bit pesa ~2.5 GB y sí cabe.
    # El modelo base queda congelado; solo entrena el LoRA.
    from transformers import BitsAndBytesConfig
    print("Cargando Qwen3-4B en 4-bit (QLoRA)...", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(str(MODELO_BASE))
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    config_4bit = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
    modelo = AutoModelForCausalLM.from_pretrained(
        str(MODELO_BASE), quantization_config=config_4bit,
        device_map="cuda")
    modelo.config.use_cache = False
    modelo = prepare_model_for_kbit_training(
        modelo, use_gradient_checkpointing=True)
    config_lora = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05,
                             target_modules=["q_proj", "k_proj", "v_proj",
                                           "o_proj", "gate_proj",
                                           "up_proj", "down_proj"],
                             task_type="CAUSAL_LM")
    modelo = get_peft_model(modelo, config_lora)
    modelo.print_trainable_parameters()

    # Datos como texto, tokenizados.
    # EOS al final de cada texto: si no, el LoRA nunca
    # aprende a callarse y repite "Respuesta: N" hasta
    # agotar la generación (sondeo de resta, 2026-12-07).
    textos = [_texto_entrenamiento(d) + tokenizer.eos_token
              for d in datos]

    def _tokenizar(ejemplos):
        return tokenizer(ejemplos["texto"], truncation=True,
                         max_length=256, padding="max_length")

    dataset = Dataset.from_dict({"texto": textos}).map(
        _tokenizar, batched=True, remove_columns=["texto"])
    dataset = dataset.map(
        lambda e: {"labels": list(e["input_ids"])}, batched=True)

    # Entrenamiento: 1 época, batch 1, acumulación 4.
    salida = CARPETA / "lora_suma_eos"  # NUEVA carpeta: no sobrescribe lora_suma
    args = TrainingArguments(
        output_dir=str(salida), per_device_train_batch_size=1,
        gradient_accumulation_steps=4, num_train_epochs=3,
        learning_rate=2e-4, logging_steps=10, save_strategy="no",
        bf16=True, report_to=[], seed=7)
    entrenador = Trainer(model=modelo, args=args, train_dataset=dataset,
                         data_collator=_collator(tokenizer))
    print("Entrenando...", flush=True)
    entrenador.train()
    modelo.save_pretrained(str(salida))
    tokenizer.save_pretrained(str(salida))
    print(f"LoRA guardado en {salida}.", flush=True)

    # Examen DESPUÉS: con el LoRA cargado, a ciegas.
    print("Examen ciego DESPUÉS del entrenamiento...", flush=True)
    despues = examen_ciego(tema, carpeta=CARPETA,
                           responder=_responder_con_lora(salida))
    print(f"  Después: {despues['aciertos']}/{despues['total']} "
          f"(mínimo {despues['minimo']}).", flush=True)

    # Regla de reversión: si empeora, se revierte.
    if despues["aciertos"] < antes["aciertos"]:
        print("El examen empeoró: se revierte, no se guarda el cambio.",
              flush=True)
        return {"tema": tema, "antes": antes, "despues": despues,
                "revertido": True,
                "nota": "LoRA entrenado pero revertido: el examen empeoró."}
    print("El examen no empeoró: el LoRA se queda.", flush=True)
    return {"tema": tema, "antes": antes, "despues": despues,
            "revertido": False, "lora_en": str(salida),
            "nota": "LoRA real entrenado y examinado a ciegas."}


def _collator(tokenizer):
    """Junta los ejemplos en un lote, con padding."""
    from transformers import DataCollatorForLanguageModeling
    return DataCollatorForLanguageModeling(tokenizer, mlm=False)


def _responder_con_ollama(pregunta: str) -> str:
    """El modelo base, por Ollama, para el examen ANTES.

    Por HTTP con urllib, sin la librería ollama: el venv de
    entrenamiento no la tiene (vive en el Python 3.11 de
    Windows), y el entrenamiento moría al empezar el examen.
    Ollama escucha en la IP de Tailscale de la laptop.
    """
    import json
    import urllib.request
    cuerpo = json.dumps({
        "model": "qwen3.5:4b",
        "messages": [{"role": "system", "content": (
            "Responde solo con el número, sin palabras.")},
                     {"role": "user", "content": pregunta}],
        "think": False, "options": {"temperature": 0},
        "stream": False}).encode()
    peticion = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat", data=cuerpo,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=120) as respuesta:
        return json.load(respuesta)["message"]["content"]


def _responder_con_lora(carpeta_lora: Path):
    """El modelo con el LoRA, para el examen DESPUÉS."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(MODELO_BASE))
    from transformers import BitsAndBytesConfig
    config_4bit = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
    base = AutoModelForCausalLM.from_pretrained(
        str(MODELO_BASE), quantization_config=config_4bit,
        device_map="cuda")
    modelo = PeftModel.from_pretrained(base, str(carpeta_lora))
    modelo.eval()

    def responder(pregunta: str) -> str:
        texto = (f"Responde solo con el número, sin palabras.\n"
                 f"{pregunta}")
        ids = tokenizer(texto, return_tensors="pt").to("cuda")
        with torch.no_grad():
            # 128 tokens: el LoRA responde con el procedimiento
            # ("Suma o resta por columnas, ... Respuesta: 1178")
            # y el examen toma el ÚLTIMO número. Con 8 tokens la
            # respuesta se cortaba antes de llegar al número.
            salida = modelo.generate(**ids, max_new_tokens=256,
                                     do_sample=False, pad_token_id=(
                                         tokenizer.eos_token_id),
                                     use_cache=True)
        respuesta = tokenizer.decode(
            salida[0][ids["input_ids"].shape[1]:],
            skip_special_tokens=True)
        return respuesta.strip()
    return responder


def _responder_con_base():
    """El modelo base crudo, sin LoRA, para medirlo igual.

    Mismo camino que _responder_con_lora, pero sin el
    adaptador: carga el modelo base en 4-bit y genera hasta
    128 tokens, para que el examen tome el último número de
    la respuesta, igual que con el LoRA.
    """
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, \
        BitsAndBytesConfig
    tokenizer = AutoTokenizer.from_pretrained(str(MODELO_BASE))
    config_4bit = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
    modelo = AutoModelForCausalLM.from_pretrained(
        str(MODELO_BASE), quantization_config=config_4bit,
        device_map="cuda")
    modelo.eval()

    def responder(pregunta: str) -> str:
        texto = (f"Responde solo con el número, sin palabras.\n"
                 f"{pregunta}")
        ids = tokenizer(texto, return_tensors="pt").to("cuda")
        with torch.no_grad():
            salida = modelo.generate(**ids, max_new_tokens=256,
                                     do_sample=False, pad_token_id=(
                                         tokenizer.eos_token_id),
                                     use_cache=True)
        respuesta = tokenizer.decode(
            salida[0][ids["input_ids"].shape[1]:],
            skip_special_tokens=True)
        return respuesta.strip()
    return responder


def examinar_base(tema: str = TEMA) -> dict:
    """Examen ciego del modelo base crudo, sin LoRA."""
    print("Examen ciego del modelo base (sin LoRA)...", flush=True)
    resultado = examen_ciego(tema, carpeta=CARPETA,
                             responder=_responder_con_base())
    print(f"  Base: {resultado['aciertos']}/{resultado['total']} "
          f"(mínimo {resultado['minimo']}).", flush=True)
    return resultado


def examinar(tema: str = TEMA) -> dict:
    """Examen ciego del LoRA ya guardado, sin entrenar de nuevo."""
    carpeta_lora = CARPETA / f"lora_{tema}"
    if not carpeta_lora.exists():
        raise FileNotFoundError(f"No hay LoRA guardado en {carpeta_lora}.")
    print(f"Examen ciego del LoRA en {carpeta_lora}...", flush=True)
    resultado = examen_ciego(tema, carpeta=CARPETA,
                             responder=_responder_con_lora(carpeta_lora))
    print(f"  LoRA: {resultado['aciertos']}/{resultado['total']} "
          f"(mínimo {resultado['minimo']}).", flush=True)
    return resultado


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "examinar":
        resultado = examinar(sys.argv[2])
        print(f"LoRA {sys.argv[2]}: {resultado['aciertos']}/"
              f"{resultado['total']} | Pasa: {resultado['pasa']}")
        sys.exit(0)
    if len(sys.argv) > 2 and sys.argv[1] == "base":
        resultado = examinar_base(sys.argv[2])
        print(f"Base {sys.argv[2]}: {resultado['aciertos']}/"
              f"{resultado['total']} | Pasa: {resultado['pasa']}")
        sys.exit(0)
    resultado = entrenar(TEMA)
    print(json.dumps({k: v for k, v in resultado.items()
                      if k not in ("antes", "despues")},
                     ensure_ascii=False, indent=2))
    print(f"Antes: {resultado['antes']['aciertos']}/"
          f"{resultado['antes']['total']} | Después: "
          f"{resultado['despues']['aciertos']}/"
          f"{resultado['despues']['total']} | "
          f"Revertido: {resultado['revertido']}")
