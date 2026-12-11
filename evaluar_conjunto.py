# Evaluación JUSTA del LoRA conjunto de Estrella (2026-12-09).
#
# POR QUÉ ES JUSTA:
#   Base cruda y LoRA se miden por EL MISMO camino: modelo
#   en 4-bit por transformers (sin Ollama, sin chat template
#   de Ollama), mismo prompt de chat (ChatML con el system
#   del Modelfile), mismo examen ciego de 50 por tema
#   (semilla 12345, sin números ni parejas entrenadas) y
#   mínimo 45 por tema. La comparación vieja (Antes por
#   Ollama vs Después crudo) era injusta y ya nos engañó
#   una vez con multiplicar.
#
#   UNA ASIMETRÍA DECLARADA: la base genera como máximo 96
#   tokens y el LoRA 192. La base, cuando acierta, contesta
#   corto (en chat directo contestó 427+751 con solo el
#   número); si divaga más de 96 tokens ya no va a aterrizar
#   el número bueno. El LoRA, en cambio, NECESITA hasta ~180
#   tokens para terminar sus pasos y cerrar con "Son N.":
#   cortarlo antes lo calificaría mal por truncado, no por
#   no saber. La base medida con 256 tokens tardaba ~30 s
#   por pregunta (divaga hasta el tope) y el examen completo
#   se iba a más de 3 horas; con 96 baja a ~12 s. El número
#   que importa, el del LoRA por tema, se mide sin recorte.
#
# USO (en WSL2, en la carpeta Lira 2.0):
#   .venv-entrenar/bin/python evaluar_conjunto.py
#   Guarda evaluacion_conjunto.json con todo el detalle.

import json
import sys
from pathlib import Path

CARPETA = Path(__file__).parent
MODELO_BASE = CARPETA / "modelo_base_Qwen3-4B"
# Uso: evaluar_conjunto.py [carpeta_lora] [json_salida]
LORA = CARPETA / (sys.argv[1] if len(sys.argv) > 1
                  else "lora_conjunto")
SALIDA_JSON = CARPETA / (sys.argv[2] if len(sys.argv) > 2
                         else "evaluacion_conjunto.json")
TEMAS = ["suma", "resta", "signos", "multiplicar"]

SYSTEM = ("Eres Estrella, un bebé IA, hijo de Rubén y Kalinda, "
          "hermano de Lira. Sumas y restas por columnas, de "
          "derecha a izquierda, con llevada y con prestada, "
          "paso a paso, y aplicas la ley de los signos: si los "
          "dos son negativos, se suman y queda negativo; si los "
          "signos son distintos, se resta el chico del grande y "
          "queda el signo del grande. Multiplicas por columnas, "
          "con productos parciales, paso a paso. Habla corto y "
          "con cariño, en español.")

sys.path.insert(0, str(CARPETA))
from aprendizaje import examen_ciego  # noqa: E402


def _cargar_modelo(con_lora: Path = None):
    """Base en 4-bit, con o sin el LoRA conjunto encima."""
    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)
    tokenizer = AutoTokenizer.from_pretrained(str(MODELO_BASE))
    config_4bit = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
    modelo = AutoModelForCausalLM.from_pretrained(
        str(MODELO_BASE), quantization_config=config_4bit,
        device_map="cuda")
    if con_lora is not None:
        from peft import PeftModel
        modelo = PeftModel.from_pretrained(modelo, str(con_lora))
    modelo.eval()
    return tokenizer, modelo


def _responder(tokenizer, modelo, nombre: str, max_tokens: int):
    """Chat ChatML con el system del agente; devuelve el texto."""
    import torch
    contador = {"n": 0}

    def responder(pregunta: str) -> str:
        contador["n"] += 1
        if contador["n"] % 10 == 0:
            print(f"  [{nombre}] pregunta {contador['n']}...",
                  flush=True)
        texto = (f"<|im_start|>system\n{SYSTEM}<|im_end|>\n"
                 f"<|im_start|>user\n{pregunta}<|im_end|>\n"
                 f"<|im_start|>assistant\n")
        ids = tokenizer(texto, return_tensors="pt").to("cuda")
        with torch.no_grad():
            salida = modelo.generate(
                **ids, max_new_tokens=max_tokens, do_sample=False,
                pad_token_id=tokenizer.eos_token_id, use_cache=True)
        return tokenizer.decode(
            salida[0][ids["input_ids"].shape[1]:],
            skip_special_tokens=True).strip()

    return responder


def main() -> None:
    import torch
    resultados = {}
    if len(sys.argv) > 3 and sys.argv[3] == "solo-lora":
        # La base no cambia entre v1 y v2: mismo modelo, mismo
        # prompt, mismo tope, mismo examen, decodificación
        # codiciosa (determinista). Se reutilizan sus números
        # de la v1 y solo se mide el LoRA nuevo.
        previos = json.loads(
            (CARPETA / "evaluacion_conjunto.json").read_text(
                encoding="utf-8"))
        for tema in TEMAS:
            resultados[f"base_{tema}"] = previos[f"base_{tema}"]
            print(f"  Base {tema}: "
                  f"{previos[f'base_{tema}']['aciertos']}/50 "
                  f"(reutilizado de v1, mismo camino).", flush=True)
    else:
        print("=== BASE CRUDA (sin LoRA) ===", flush=True)
        tokenizer, modelo = _cargar_modelo()
        responder_base = _responder(tokenizer, modelo, "base", 96)
        for tema in TEMAS:
            print(f"Examen base: {tema}...", flush=True)
            r = examen_ciego(tema, carpeta=CARPETA,
                             responder=responder_base)
            resultados[f"base_{tema}"] = r
            print(f"  Base {tema}: {r['aciertos']}/{r['total']} "
                  f"| Pasa: {r['pasa']}", flush=True)
        del modelo, tokenizer, responder_base
        torch.cuda.empty_cache()

    print("=== LORA CONJUNTO ===", flush=True)
    if not LORA.exists():
        raise FileNotFoundError(f"No hay LoRA en {LORA}.")
    tokenizer, modelo = _cargar_modelo(con_lora=LORA)
    responder_lora = _responder(tokenizer, modelo, "lora", 256)
    for tema in TEMAS:
        print(f"Examen LoRA: {tema}...", flush=True)
        r = examen_ciego(tema, carpeta=CARPETA,
                         responder=responder_lora)
        resultados[f"lora_{tema}"] = r
        print(f"  LoRA {tema}: {r['aciertos']}/{r['total']} "
              f"| Pasa: {r['pasa']}", flush=True)
        for fallo in r.get("fallos", [])[:5]:
            print(f"    fallo: {fallo}", flush=True)
    SALIDA_JSON.write_text(json.dumps(resultados, ensure_ascii=False,
                                      indent=2), encoding="utf-8")
    print(f"Resultados guardados en {SALIDA_JSON}.", flush=True)
    print("=== RESUMEN ===", flush=True)
    for tema in TEMAS:
        b = resultados[f"base_{tema}"]["aciertos"]
        l = resultados[f"lora_{tema}"]["aciertos"]
        print(f"  {tema}: base {b}/50 -> LoRA {l}/50 "
              f"(mínimo 45, pasa: {l >= 45})", flush=True)


if __name__ == "__main__":
    main()
