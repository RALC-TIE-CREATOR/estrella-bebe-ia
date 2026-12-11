# SBOM — Lista de componentes de software de Estrella

> Trabajo final del curso **Intel AI for Future Workforce — Agentic AI**,
> Unidad 5 (el entrenamiento). Estudiante: Rubén Antonio Lecona Curto.
> Preparado por Kalinda Vega, 2026-12-11. Entrega: lunes 2026-12-14.
> Generado desde `requirements.txt`, con versiones verificadas contra los
> entornos reales el 2026-12-11 (`pip freeze` del Python 3.11 de Windows
> y site-packages de `.venv-entrenar` en WSL).

## Componentes

### Modelo y runtime de inferencia

| Componente | Versión / detalle | Para qué | Origen |
|---|---|---|---|
| Qwen3-4B (modelo base) | 4,2 mil M de parámetros, contexto 262144, embedding 2560; model card en Hugging Face | Cerebro base del bebé | Descargado; no se sube al repositorio |
| `qwen3.5:4b` (en Ollama) | Etiqueta de Ollama del modelo base | Inferencia local | `ollama pull qwen3.5:4b` |
| `estrella-suma-resta-signos-multiplicar` | GGUF q8_0, 4,28 GB, fusión de 4 adaptadores LoRA dedicados | Modelo del agente | Creado en local desde el GGUF fusionado; no se sube al repositorio |
| Adaptadores LoRA por tema | `lora_suma_eos`, `lora_resta`, `lora_signos`, `lora_multiplicar`; ~66 MB cada uno, r=8, alpha=16 | Memoria procedimental (nivel 4) | Entrenados en local; no se suben al repositorio |
| Ollama | **0.40.21** (verificado 2026-12-07) | Runtime de inferencia local | Instalado en la laptop |
| llama.cpp | Sin versión fijada en el repo | Conversión del modelo fusionado a GGUF (`convert_hf_to_gguf.py --outtype q8_0`) | Solo en la cadena de fusión/conversión |

### Lenguaje y bibliotecas (desde `requirements.txt`)

| Componente | Versión | Para qué | Entorno |
|---|---|---|---|
| Python | **3.11.9** (agente, Windows) | Runtime completo del agente | Windows |
| `ollama` (cliente Python) | **0.6.5** | El agente habla con el modelo local | Windows, Python 3.11 |
| `torch` (PyTorch) | **2.14.1+cu126** | Entrenamiento QLoRA y práctica enrutada | WSL, `.venv-entrenar`, GPU |
| `transformers` | **5.26.0** | Carga de la base en 4-bit y generación | WSL, `.venv-entrenar` |
| `peft` | **0.22.0** | Adaptadores LoRA (carga y activación por tema) | WSL, `.venv-entrenar` |
| `accelerate` | **1.16.0** | Entrenamiento | WSL, `.venv-entrenar` |
| `bitsandbytes` | **0.50.2** | Cuantización 4-bit (QLoRA) | WSL, `.venv-entrenar` |
| `datasets` | **5.2.0** | Datos de entrenamiento de los adaptadores | WSL, `.venv-entrenar` |
| `numpy` | **2.5.5** | Base numérica del entrenamiento | WSL, `.venv-entrenar` |

La maestra Gemini se llama por HTTP con la biblioteca estándar de Python
(`urllib.request` en `comunicacion.py`): no hay paquete cliente de Gemini
en las dependencias.

### Código propio (sin dependencias de frameworks de agentes)

Todo el runtime es Python a mano, sin LangChain ni LangGraph (decisión de
diseño): `agente_bebe.py`, `herramientas.py`, `memoria.py`, `juicio.py`,
`consolidar.py`, `cuaderno.py`, `aprender_solo.py`, `aprender_nuevo.py`,
`comunicacion.py`, `certificar.py`, `enrutador.py`, entre otros. Verificado
el 2026-12-10: ningún archivo `.py` del proyecto contiene «langchain»,
«langgraph», «langsmith» ni «mcp», y no hay `.env` en el proyecto.

### Servicios externos

| Servicio | Para qué | Qué sale de la máquina |
|---|---|---|
| API de Gemini | Maestra: lecciones y ejercicios de temas nuevos | Solo el tema y los ejercicios del autoaprendizaje; la llave va por variable de entorno, nunca en el código ni en el repositorio |

Es el único servicio externo. La inferencia y la práctica a mano son
locales y funcionan sin internet (ver `SOVEREIGNTY.md`).

### Qué NO va en el repositorio

Modelos (base, GGUF, adaptadores), `.env` y llaves, logs de sesión,
estado del bebé, entorno virtual de entrenamiento y archivos personales.
Todo ello está excluido en `.gitignore`. El modelo base se descarga con
`ollama pull` y el del agente se crea en local desde el GGUF fusionado
(receta de ejemplo: `Modelfile_estrella_suma`).

## Pendiente antes de la entrega

- Verificar la instalación del paquete en una carpeta limpia siguiendo
  el README.

---

*Preparado por Kalinda Vega, 2026-12-11.*
