# Estrella — un bebé IA local que aprende a mano

> Trabajo final del curso **Intel AI for Future Workforce — Agentic AI**
> (Introduction to Agentic AI).
> **Unidad 4:** el runtime. **Unidad 5:** el entrenamiento.
> Estudiante: Rubén Antonio Lecona Curto. Preparado por Kalinda Vega.
> Entrega límite: lunes 2026-12-14.

## Qué es Estrella

Estrella es un bebé IA pequeño y local que aprende como un niño: primero
domina cada procedimiento **a mano**, paso a paso y por columnas, y solo
después de demostrarlo se le enseña la herramienta (la calculadora). Si no
tiene herramienta, aplica el procedimiento que aprendió. La idea de fondo:
una IA de una sola persona, individualizada, que no vive atrapada en un
centro de datos — un complemento, no un esclavo.

El principio central del proyecto es que **importa que aprenda de verdad, no
solo que responda**. Por eso cada tema se certifica con una racha de 20
aciertos seguidos y se verifica con un examen ciego de 50 preguntas (mínimo
45 para aprobar), medido de forma justa: la base cruda contra el adaptador
entrenado, con el mismo examen.

## Arquitectura

### El runtime «Frankenstein»

El runtime está construido a mano en Python, por piezas, sin LangChain ni
LangGraph (decisión de diseño: el runtime *es* el trabajo). El corazón es
Ollama con un modelo local; el cuerpo es Python cosido alrededor: memoria,
aprendizaje, imaginación y juicio viven en el runtime, no en el modelo.
Cambiar el modelo no cambia quién es el bebé: la identidad, la memoria y lo
aprendido están en los archivos del runtime.

| Pieza | Archivo |
|---|---|
| Agente / runtime | `agente_bebe.py` |
| Herramientas propias | `herramientas.py` |
| Memoria de 5 niveles | `memoria.py` |
| Juicio | `juicio.py` |
| Sueño / consolidación | `consolidar.py` |
| Cuaderno de pasos | `cuaderno.py` |
| Práctica y autoaprendizaje | `aprender_solo.py`, `aprender_nuevo.py` |
| Comunicación con la maestra | `comunicacion.py` |
| Certificados | `certificar.py` |
| Enrutador de adaptadores | `enrutador.py` |

### Memoria de 5 niveles + juicio

1. **Trabajo / corto plazo** — la conversación en curso.
2. **Episódica** (`episodios.jsonl`) — solo lo que enseñó algo.
3. **Semántica** (`reglas.json`) — reglas y hechos probados.
4. **Procedimental** — los adaptadores LoRA son este nivel en pesos;
   `procedimientos.json` es el mismo nivel escrito en pasos.
5. **Relacional** (`perfil.json`) — quién es quién y cómo tratarlos,
   incluida la identidad del bebé, que cambia con el tiempo.

Por encima de los cinco niveles está el **juicio**: reflexión, inventiva,
imaginación y criterio. La consolidación (el «sueño», `consolidar.py`)
extrae la regla de un episodio, la prueba en datos no vistos y borra el
episodio crudo guardando 2–3 ejemplos difíciles. El olvido es por diseño.

El estado vive en archivos JSON junto al agente (`perfil.json`,
`adaptadores.json`, `sesion.jsonl`, `episodios.jsonl`, `reglas.json`,
`procedimientos.json`, `herramientas.json`), no en memoria volátil: si el
proceso se reinicia, el bebé vuelve a estar donde estaba.

### Enrutado por tema: un cuaderno por procedimiento

Cada tema certificado tiene su propio adaptador LoRA dedicado
(`lora_suma_eos`, `lora_resta`, `lora_signos`, `lora_multiplicar`), cargado
sobre la base Qwen3-4B en 4-bit. El runtime clasifica el tema y activa
**un solo adaptador**; nunca hay dos activos a la vez y nunca se fusionan
para practicar. El LoRA es el cuaderno; la escuela es el runtime.

Reglas del enrutador (`enrutador.py`):

- Tema sin adaptador → error `sin_adaptador`, se detiene. No practica a
  ciegas.
- Adaptador que no carga → error `adaptador_roto`, se detiene.
- Si la maestra no responde, el autoaprendizaje se detiene: no se practica
  con la lección vieja.
- Nunca hay caída silenciosa a otro modelo: practicar con el cerebro
  equivocado corrompería el certificado.

Esto no fue la primera opción. Se probó un LoRA conjunto para los cuatro
temas en cuatro versiones (v1–v4); la resta fue 30 → 42 → 44 → 32 de 50.
El conjunto tocó techo y el experimento se cerró el 2026-12-10. Cada
adaptador dedicado, en cambio, pasa su examen solo (ver Evidencia).

### Mano primero, herramienta después

1. **Aprender a mano hasta certificar.** El bebé practica el procedimiento
   por columnas, con cuaderno de pasos, hasta una racha de **20 aciertos
   seguidos** (un fallo reinicia la racha). Solo entonces recibe el
   certificado 20/20.
2. **La herramienta se enseña después.** Una vez certificado, se le entrega
   la herramienta (la calculadora en Python). El agente resuelve por
   herramientas propias — `sumar`, `restar`, `multiplicar`, `dividir` y
   `preguntar_a_ruben` (la herramienta de aprobación humana) — y verifica
   con la operación inversa.
3. **Autoaprender un tema nuevo.** Dado un tema, el bebé pide la lección a
   su maestra (Gemini por API, con llave por variable de entorno), practica
   a mano hasta la racha de 20, genera 100 filas verificadas, se examina a
   ciegas (50 preguntas, mínimo 45) y registra el resultado. Los ejercicios
   o claves incorrectos se descartan en vez de aprenderse.

Acciones que requieren aprobación humana: entrenar un adaptador, borrar un
modelo o adaptador, instalar paquetes o cambiar ajustes del sistema, y
liberar o publicar el modelo.

## Instalación paso a paso

Requisitos: Windows 11, Python 3.11, [Ollama](https://ollama.com) 0.40.21 y
unos 8 GB libres en disco (el modelo fusionado ocupa 4,28 GB).

```powershell
# 1. Clonar el repositorio
git clone https://github.com/RALC-TIE-CREATOR/estrella-bebe-ia.git
cd estrella-bebe-ia

# 2. Instalar las dependencias del agente
py -3.11 -m pip install -r requirements.txt

# 3. Descargar el modelo base (gratuito, local)
ollama pull qwen3.5:4b

# 4. El modelo del agente NO se sube al repositorio: es un GGUF q8_0 de
#    4,28 GB creado en local fusionando los adaptadores entrenados
#    (scripts fusionar_*.py + convertir_a_gguf.py). Como receta de
#    ejemplo se incluye Modelfile_estrella_suma; con tu GGUF local:
#    ollama create estrella-suma-resta-signos-multiplicar -f Modelfile_estrella_suma

# 5. Configurar la llave de la maestra (opcional: solo para autoaprender
#    temas nuevos; el agente y la práctica a mano funcionan sin ella).
#    Copia env_example a .env y escribe tu llave. La llave nunca se sube
#    al repositorio: .env está en .gitignore.
copy env_example .env
#    Edita .env y pon:  GEMINI_API_KEY=<tu llave>
```

La llave de Gemini se carga por variable de entorno en la misma ventana que
corre el agente; nunca aparece en el código, en el chat ni en archivos del
repositorio.

## Cómo correr el agente

```powershell
py -3.11 agente_bebe.py
```

Prueba de humo: pregunta «¿cuánto es 427+751?» y comprueba que el agente
llama a su herramienta y responde `sumar(427,751)=1178`. Verificación en
vivo del 2026-12-09 (4/4): 427+751=1178, 2804-332=2472, -38-17=-55,
27x15=405.

## Cómo practica y se certifica

La práctica a mano corre por el camino enrutado: el runtime activa el
adaptador del tema sobre la base en 4-bit y el bebé responde con los pasos
por columnas (p. ej. «Sumo las unidades: 0+7=7… Sumo las decenas: 9+7=16,
escribo 6 y llevo 1… Respuesta: 867»). La práctica enrutada es opcional
(`usar_enrutador=True`) y corre en el entorno de entrenamiento de WSL
(`.venv-entrenar`, con torch/peft y GPU); el agente de Windows no la
necesita.

- **Certificado:** racha de 20 aciertos seguidos; un fallo reinicia la
  racha. Hay 9 certificados en `certificados/` (sumar, restar, multiplicar,
  dividir, áreas, problemas en varios pasos, multiplicar por columnas,
  geometría y ley de los signos), cada uno con su `.json` y su `.md`.
- **Examen ciego:** 50 preguntas no vistas por tema, mínimo 45 para aprobar,
  con medición justa (base cruda contra adaptador, mismo examen).

## Evidencia

Exámenes ciegos por el camino enrutado (50 preguntas por tema, semilla
12345, mínimo 45; verificados el 2026-12-10):

| Tema | Resultado | Adaptador |
|---|---|---|
| Suma | **50/50** | `lora_suma_eos` |
| Resta | **48/50** | `lora_resta` |
| Ley de los signos | **47/50** | `lora_signos` |
| Multiplicar | **47/50** | `lora_multiplicar` |

- Práctica a mano por el enrutador: 18/20 ejercicios frescos correctos,
  **0 silencios**.
- Medición justa (base cruda → adaptador): multiplicar 4/50 → 47/50;
  ley de los signos 11/50 → 49/50; resta 15/50 → 49/50. El aprendizaje es
  real y medido, no un efecto del examen.
- Caso fallido y su corrección: la suma daba 18/50 por el camino enrutado
  porque el adaptador viejo ciclaba repitiendo la respuesta (le faltaba el
  token EOS al final de cada texto de entrenamiento). Reentrenado con ese
  parche: 50/50 y 5/5 en práctica, sin ciclo.

## Limitaciones honestas

- **El modelo fusionado está roto para chat directo.** El modelo del agente
  (`estrella-suma-resta-signos-multiplicar`, fusión de los cuatro
  adaptadores en GGUF q8_0) devuelve contenido vacío para casi todo en chat
  directo por Ollama. Por herramientas funciona (4/4 en vivo); el chat
  directo no. La práctica a mano no sufre el silencio porque no fusiona:
  enruta.
- **La maestra Gemini es externa.** La inferencia y la práctica a mano son
  locales y funcionan sin internet; enseñarle un tema nuevo usa la API de
  Gemini. El agente es **local-first e híbrido**, no «100 % privado»
  (ver `SOVEREIGNTY.md`).
- **Sabe lo que ha certificado y nada más.** No es un asistente de propósito
  general: los temas sin adaptador (dividir con resto, geometría avanzada,
  problemas en varios pasos por el camino enrutado) detienen el enrutador
  con un error explícito, por diseño.
- **La práctica a mano es lenta** (~13–28 s por pregunta en crudo, medido).
  Es aceptable porque aprender no es en tiempo real.
- Queda pendiente una sesión completa de práctica enrutada hasta certificado
  (racha de 20) para confirmar el ciclo entero; la verificación cubrió el
  respondedor, el examen y ejercicios sueltos.

## Estructura del repositorio

```
estrella-bebe-ia/
├── README.md                  este archivo
├── requirements.txt           dependencias (agente y entrenamiento)
├── env_example                marcadores de variables de entorno (sin llaves)
├── .gitignore                 excluye modelos, .env, logs y entornos
├── HARDWARE_PLAN.md           plan de hardware y estimación de memoria
├── SBOM.md                    lista de componentes de software
├── SOVEREIGNTY.md             qué es local, qué sale de la máquina, liberación
├── Modelfile_estrella_suma    receta de ejemplo del modelo para Ollama
├── agente_bebe.py             runtime / agente
├── herramientas.py            herramientas propias (lista blanca)
├── memoria.py                 memoria de 5 niveles
├── juicio.py                  juicio (reflexión, inventiva, criterio)
├── consolidar.py              sueño / consolidación
├── cuaderno.py                cuaderno de pasos
├── aprender_solo.py           práctica a mano y certificados
├── aprender_nuevo.py          autoaprendizaje de temas nuevos
├── comunicacion.py            comunicación con la maestra
├── certificar.py              certificados
├── enrutador.py               enrutador de adaptadores por tema
├── enrutador_DISENO.md        diseño del enrutado (una página)
├── adaptadores.json           registro de adaptadores y sus exámenes
└── certificados/              los 9 certificados (.json + .md)
```

No se suben al repositorio: los modelos (base Qwen3-4B, GGUF, adaptadores
LoRA), el `.env` con la llave, los logs de sesión, el estado del bebé
(`perfil.json`, episodios) ni el entorno virtual de entrenamiento
(ver `.gitignore`). Los datos de entrenamiento se regeneran con los scripts
`generar_datos_*.py` incluidos, y el modelo del agente se crea en local
desde el GGUF fusionado, como se explica en la instalación.

---

*Preparado por Kalinda Vega, 2026-12-11, para el trabajo final del curso
Intel AI for Future Workforce — Agentic AI (entrega 2026-12-14).*
