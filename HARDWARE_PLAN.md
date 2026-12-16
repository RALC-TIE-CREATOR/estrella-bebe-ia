# Plan de hardware — Estrella, bebé IA local

> Trabajo final del curso **Intel AI for Future Workforce — Agentic AI**,
> Unidad 5 (el entrenamiento). Estudiante: Rubén Antonio Lecona Curto.
> Preparado por Kalinda Vega, 2026-12-11. Entrega: lunes 2026-12-14.

## Perfil de la máquina

| Componente | Detalle |
|---|---|
| Equipo | Acer Nitro ANV15-51 (laptop), Windows 64-bit |
| CPU | Intel i5-13420H |
| RAM | 16 GB |
| GPU | NVIDIA RTX 4050 Laptop, **6 GB de VRAM** |
| Almacenamiento | 954 GB en dos discos (C: y D:) |

La máquina se mostrará en el video con el Administrador de tareas en
Rendimiento (CPU, GPU, memoria) junto a la demo, para que el perfil
declarado y el hardware en uso sean el mismo.

## Modelo y runtime

- **Modelo base:** Qwen3-4B (4,2 mil millones de parámetros, contexto
  262144, embedding 2560), con su model card en Hugging Face. En Ollama se
  descarga como `qwen3.5:4b`.
- **Cuantización:** GGUF **q8_0** convertido con llama.cpp, de **7,6 GB**
  (base en disco) a **4,28 GB** (GGUF). El modelo del agente
  (`estrella-suma-resta-signos-multiplicar`) es esa fusión cuantizada.
- **Runtime de inferencia:** **Ollama 0.40.21**, servido en local. No se
  usa OpenVINO: es una decisión documentada del estudiante, a criterio del
  profesor y sin afirmar un acuerdo cerrado con él, porque Ollama es el
  runtime que ya corre el modelo en esta máquina. La
  equivalencia que se documenta es la misma idea — modelo local,
  cuantizado, servido en local — con otro runtime.
- **Adaptadores LoRA por tema:** ~**66 MB** cada uno (r=8, alpha=16,
  dropout 0.05, targets q/k/v/o/gate/up/down, ~16,5 M de parámetros
  entrenables, 0,41 % del modelo). Cuatro temas: suma, resta, ley de los
  signos y multiplicar.

## Estimación de memoria

| Pieza | Tamaño | Dónde vive |
|---|---|---|
| Modelo del agente (GGUF q8_0) | 4,28 GB | VRAM de la RTX 4050 (6 GB) vía Ollama |
| Modelo base para práctica enrutada | 4-bit (QLoRA) sobre Qwen3-4B | GPU, en el entorno de entrenamiento de WSL |
| Adaptador LoRA activo | ~66 MB | GPU, uno solo activo a la vez (enrutado) |
| Estado del runtime (JSON) | KB | Disco, junto al agente |
| Certificados y datos de entrenamiento | KB–MB | Disco |

El modelo cuantizado de 4,28 GB cabe en los 6 GB de VRAM con margen para el
contexto de la conversación y el adaptador activo. La carga de la base en
4-bit para la práctica enrutada tarda ~4,5 min desde disco (medido
2026-12-10); cambiar entre adaptadores ya cargados es prácticamente
instantáneo (~0,03 s, medido).

**Latencia medida (práctica a mano en crudo):** ~13 s por pregunta en
resta, ~19 s en signos, ~20 s en multiplicar y ~28 s en suma (examen
ciego, 2026-12-10). Aprender no es en tiempo real, así que esa latencia es
aceptable; la demo del agente por herramientas es mucho más rápida y su
tiempo de respuesta se mostrará visible en el video.

## Qué se perdió al comprimir, y cómo se comprobó

La compresión (q8_0) y el entrenamiento se comprobaron con examen ciego,
con medición justa (base cruda contra adaptador, mismo examen de 50,
mínimo 45):

| Tema | Base cruda | Adaptador entrenado |
|---|---|---|
| Multiplicar | 4/50 | **47/50** |
| Ley de los signos | 11/50 | **49/50** (dedicado) |
| Resta | 15/50 | **49/50** (dedicado) |

Por el camino enrutado completo, los cuatro temas pasan: suma 50/50,
resta 48/50, signos 47/50, multiplicar 47/50 (2026-12-10). La conclusión
honesta: la compresión no es lo que enseña; lo que enseña es el LoRA. Lo
que sí se perdió, y se declara, es el chat directo del modelo fusionado,
que se queda en silencio (ver `SOVEREIGNTY.md` y las limitaciones del
README): por herramientas el agente funciona, en chat directo no.

## Si no cupiera: plan de respaldo

Si el modelo no cupiera en la máquina, el orden de respaldo sería:

1. **Cuantizar más** (q8_0 → q4) y volver a medir con el mismo examen
   ciego antes de aceptar la pérdida.
2. **Un modelo base más pequeño** de la misma familia, reentrenando los
   adaptadores y reverificando cada tema contra el mínimo 45.
3. **Una máquina con más VRAM** para el entrenamiento, manteniendo la
   inferencia en local.
4. **La nube solo como último recurso y declarado:** si la inferencia
   tuviera que salir de la máquina, la afirmación «local-first» dejaría de
   ser verdad y habría que reescribirla. La nube no es el respaldo por
   defecto de este proyecto: el principio central es que el bebé no viva
   atrapado en un centro de datos. Hoy, de hecho, lo único externo es la
   maestra Gemini (ver `SOVEREIGNTY.md`).

## Disco

El proyecto vive en la carpeta «Lira 2.0»; el trabajo pesado (fusión,
conversión a GGUF, entrenamientos) va al disco D:. Aviso registrado el
2026-12-10: C: estaba al 98 % (11 GB libres), así que antes de grabar el
video hay que revisar el espacio; el modelo del agente (4,28 GB) y los
temporales de grabación lo necesitan.

---

*Preparado por Kalinda Vega, 2026-12-11.*
