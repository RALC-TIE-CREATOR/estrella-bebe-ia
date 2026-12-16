# Pieza 18: enrutado por el runtime — un adaptador por tema, sin fusionar.
#
# Decisión de Rubén (2026-12-10, opción A): el LoRA conjunto tocó techo
# (resta 30→42→44→32) y se cerró. La práctica a mano ya no abre siempre
# el mismo cuaderno: el runtime abre el adaptador dedicado del tema que
# se practica — lora_suma, lora_resta, lora_signos, lora_multiplicar
# o lora_dividir_con_resto —,
# cada uno medido por separado en examen ciego.
#
# CÓMO CARGA:
#   La base (modelo_base_Qwen3-4B) se carga UNA vez en 4-bit por
#   transformers, en la GPU. Cada adaptador se carga sobre esa base con
#   `PeftModel.load_adapter` y se activa con `set_adapter`. Nunca hay
#   dos activos a la vez y nunca se fusiona nada: sin `merge_and_unload`,
#   sin GGUF nuevo, sin `ollama create`. La fusión es lo que rompió el
#   chat directo del modelo fusionado.
#
# EL PROMPT ES EL MEDIDO:
#   El respondedor usa el prompt exacto con el que se midió cada
#   adaptador dedicado (entrenar_lora.py, `_responder_con_lora`):
#   texto plano "Responde solo con el número, sin palabras." más la
#   pregunta, sin ChatML y sin system largo. El adaptador escribe sus
#   pasos y cierra con "Respuesta: N" (en división con resto:
#   "Respuesta: cociente N, resto R"); el que califica toma el último
#   número o la pareja explícita, según el tema.
#
# DÓNDE CORRE:
#   Solo en el venv de entrenamiento de WSL (.venv-entrenar), que es
#   donde viven torch, peft y la GPU. El agente corre en el Python 3.11
#   de Windows, sin torch: por eso la práctica enrutada es OPTATIVA
#   (`usar_enrutador=True`) y el camino por defecto sigue siendo Ollama.
#   Si el tema no tiene adaptador, el enrutador NO cae a Ollama ni a la
#   base: devuelve un error claro y la práctica se para. Practicar con
#   el cerebro equivocado corrompería el certificado.
#
# REGISTRO:
#   `adaptadores.json`, en esta misma carpeta: por tema, carpeta del
#   adaptador, examen ciego (aciertos/50, fecha, mínimo 45) y si está
#   aceptado. Solo los aceptados los usa el enrutador.

import json
import time
from pathlib import Path

CARPETA = Path(__file__).parent
REGISTRO = CARPETA / "adaptadores.json"
MODELO_BASE = CARPETA / "modelo_base_Qwen3-4B"

# Mapa por defecto si no existe el registro (el registro manda).
ADAPTADORES_DEFECTO = {
    "suma": "lora_suma",
    "resta": "lora_resta",
    "signos": "lora_signos",
    "multiplicar": "lora_multiplicar",
}

PROMPT_ENCABEZADO = "Responde solo con el número, sin palabras."
MAX_TOKENS = 256


class SinAdaptador(Exception):
    """El tema no tiene adaptador dedicado aceptado."""


class AdaptadorRoto(Exception):
    """El adaptador no se pudo cargar."""


def clasificar_tema(tema: str):
    """Normaliza el texto del tema a una clave de adaptador.

    Por palabras completas, no por subcadena: "dividir con resto"
    NO es resta ("resto" no es "restar"). El tema exterior manda:
    un ejercicio de signos contiene una resta dentro, pero se
    practica como signos.
    """
    texto = (tema or "").lower().replace("-", " ").replace("_", " ")
    texto = texto.replace("ó", "o")
    palabras = texto.split()
    if (any(palabra.startswith(("divid", "divis"))
            for palabra in palabras)
            and any(palabra == "resto" for palabra in palabras)):
        return "dividir_con_resto"
    if any(palabra.startswith("signo") for palabra in palabras):
        return "signos"
    if any(palabra.startswith("multiplic") for palabra in palabras):
        return "multiplicar"
    if any(palabra in ("resta", "restar") for palabra in palabras):
        return "resta"
    if any(palabra in ("suma", "sumar") for palabra in palabras):
        return "suma"
    return None


def leer_registro(carpeta: Path = CARPETA) -> dict:
    """El registro de adaptadores; si no existe, el mapa por defecto."""
    archivo = Path(carpeta) / "adaptadores.json"
    if not archivo.exists():
        return {clave: {"carpeta": nombre, "aceptado": True}
                for clave, nombre in ADAPTADORES_DEFECTO.items()}
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8"))
    except Exception:
        return {}
    registro = {}
    for clave, info in datos.get("adaptadores", {}).items():
        registro[clave] = info
    return registro


class Enrutador:
    """Una base en 4-bit y adaptadores dedicados, uno activo a la vez."""

    def __init__(self, carpeta: Path = CARPETA):
        self.carpeta = Path(carpeta)
        self.registro = leer_registro(self.carpeta)
        self.tokenizer = None
        self.modelo = None
        self.activo = None
        self.cargados = set()
        self.tiempos = {"carga_base_s": None, "cambios": []}

    # -- carga ------------------------------------------------------

    def _cargar_base(self):
        import torch
        from transformers import (AutoModelForCausalLM, AutoTokenizer,
                                  BitsAndBytesConfig)
        inicio = time.time()
        self.tokenizer = AutoTokenizer.from_pretrained(str(MODELO_BASE))
        config_4bit = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
        self.modelo = AutoModelForCausalLM.from_pretrained(
            str(MODELO_BASE), quantization_config=config_4bit,
            device_map="cuda")
        self.modelo.eval()
        self.tiempos["carga_base_s"] = round(time.time() - inicio, 1)

    def preparar(self, tema: str) -> str:
        """Clasifica el tema y deja su adaptador activo y cargado.

        Devuelve la clave del tema. Levanta SinAdaptador si el tema
        no tiene adaptador aceptado, y AdaptadorRoto si no carga.
        Se llama ANTES de practicar, para fallar rápido y no
        practicar a ciegas con el cerebro equivocado.
        """
        clave = clasificar_tema(tema)
        if clave is None:
            raise SinAdaptador(
                f"No sé qué adaptador toca para el tema '{tema}'. "
                "No practico sin saber qué cuaderno abrir.")
        self.activar(clave)
        return clave

    def activar(self, clave: str) -> dict:
        """Activa el adaptador de `clave`; lo carga si hace falta.

        Devuelve {"clave": ..., "cambio_s": ...}. Si el tema no
        tiene adaptador aceptado, levanta SinAdaptador; si no
        carga, AdaptadorRoto. Nunca cae a otro adaptador.
        """
        info = self.registro.get(clave)
        if not info or not info.get("aceptado", False):
            raise SinAdaptador(
                f"El tema '{clave}' no tiene adaptador dedicado "
                "aceptado. No practico sin el cuaderno que toca.")
        if self.modelo is None:
            self._cargar_base()
        if clave == self.activo:
            return {"clave": clave, "cambio_s": 0.0}
        inicio = time.time()
        carpeta_adaptador = self.carpeta / info["carpeta"]
        if not carpeta_adaptador.exists():
            raise AdaptadorRoto(
                f"No está la carpeta del adaptador: {carpeta_adaptador}.")
        try:
            if clave not in self.cargados:
                if not self.cargados:
                    # El primer adaptador entra con from_pretrained.
                    from peft import PeftModel
                    self.modelo = PeftModel.from_pretrained(
                        self.modelo, str(carpeta_adaptador),
                        adapter_name=clave)
                else:
                    self.modelo.load_adapter(str(carpeta_adaptador),
                                             adapter_name=clave)
                self.cargados.add(clave)
            self.modelo.set_adapter(clave)
        except (SinAdaptador, AdaptadorRoto):
            raise
        except Exception as error:  # noqa: BLE001 - se reporta, no se finge
            raise AdaptadorRoto(
                f"No se pudo cargar el adaptador '{clave}': {error}.")
        self.activo = clave
        cambio = round(time.time() - inicio, 2)
        self.tiempos["cambios"].append({"a": clave, "s": cambio})
        return {"clave": clave, "cambio_s": cambio}

    # -- responder --------------------------------------------------

    def responder(self, tema: str, pregunta: str, pista: str = "") -> str:
        """Responde a mano con el adaptador del tema.

        Mismo prompt con el que se midió el adaptador dedicado:
        texto plano, sin ChatML. El adaptador escribe sus pasos y
        cierra con "Respuesta: N"; el que califica toma el último
        número.
        """
        import torch
        clave = clasificar_tema(tema)
        if clave is None:
            raise SinAdaptador(
                f"No sé qué adaptador toca para el tema '{tema}'. "
                "No practico sin saber qué cuaderno abrir.")
        self.activar(clave)
        texto = pregunta.strip()
        if not texto.startswith("¿"):
            texto = f"¿cuánto es {texto}?"
        prompt = f"{PROMPT_ENCABEZADO}\n{texto}"
        if pista:
            prompt = f"{pista}\nAhora hazlo tú: {prompt}"
        ids = self.tokenizer(prompt, return_tensors="pt").to("cuda")
        with torch.no_grad():
            salida = self.modelo.generate(
                **ids, max_new_tokens=MAX_TOKENS, do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id,
                use_cache=True)
        return self.tokenizer.decode(
            salida[0][ids["input_ids"].shape[1]:],
            skip_special_tokens=True).strip()

    def respondedor_para(self, tema: str):
        """Devuelve (pregunta, pista='') -> texto, para aprender_solo
        y practicar. El tema queda fijado al crearla."""
        def _responder(pregunta: str, pista: str = "") -> str:
            try:
                return self.responder(tema, pregunta, pista)
            except (SinAdaptador, AdaptadorRoto) as error:
                return f"ERROR: {error}"
        return _responder

    def respondedor_examen(self, tema: str):
        """Devuelve (pregunta) -> texto, para examen_ciego."""
        def _responder(pregunta: str) -> str:
            try:
                return self.responder(tema, pregunta)
            except (SinAdaptador, AdaptadorRoto) as error:
                return f"ERROR: {error}"
        return _responder


# ---- Auto-prueba (solo cuando se corre este archivo directamente) ----

def _prueba() -> None:
    """Sin GPU: clasificador y registro. Con GPU no hay prueba aquí;
    la verificación real es verificar_enrutado.py."""
    assert clasificar_tema("sumar por columnas con llevada") == "suma"
    assert clasificar_tema("restar por columnas con llevada") == "resta"
    assert clasificar_tema("ley de los signos") == "signos"
    assert clasificar_tema("multiplicar por columnas") == "multiplicar"
    assert clasificar_tema("multiplicar por 2 cifras") == "multiplicar"
    assert clasificar_tema("dividir con resto") == "dividir_con_resto"
    assert clasificar_tema("dividir_con_resto") == "dividir_con_resto"
    assert clasificar_tema("división con resto") == "dividir_con_resto"
    assert clasificar_tema("geometría: áreas") is None
    assert clasificar_tema("problemas en varios pasos") is None
    assert clasificar_tema("sumar y restar") == "resta"
    assert clasificar_tema("") is None
    registro = leer_registro()
    assert set(registro) >= {"suma", "resta", "signos", "multiplicar"}
    assert all(info.get("aceptado") for info in registro.values())
    print("Prueba superada: el clasificador y el registro están bien.")


if __name__ == "__main__":
    _prueba()
