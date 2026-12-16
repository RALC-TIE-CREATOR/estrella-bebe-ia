# Pieza 19 — Ruta conversacional del runtime

Fecha: 2026-12-16. Decidida por Rubén el mismo día, tras la
revisión de comunicación.

## El problema, medido

- Modelo fusionado (`estrella-suma-resta-signos-multiplicar`)
  en chat directo: **vacío 5/5** («Hola», «¿Cómo te llamas?»,
  «¿Qué es un perro?», «¿De qué color es el cielo?»,
  «¿Cuánto es 427+751?»). Emite prácticamente solo el fin de
  respuesta.
- Agente con herramientas: la aritmética sale por respaldo del
  runtime (Python calcula), pero una pregunta general también
  queda muda.
- Base `qwen3.5:4b`: conversa y razona bien, pero se identifica
  como Qwen: la identidad no vive en sus pesos.
- Adaptadores enrutados: cuadernos especialistas excelentes
  (resta 20/20 el 2026-12-16, certificado emitido); fuera de
  tema degeneran en secuencias numéricas. No son conversación.

Evidencia: `practica_enrutada_y_comunicacion_2026-12-16.json`.

## El diseño: separar los trabajos, como el enrutado

Tres rutas, cada una con su cerebro, ninguna sustituye a otra:

1. **Conversación general** → base local `qwen3.5:4b` por
   Ollama, con prompt de sistema construido en cada turno desde
   `perfil.json` y los certificados (`conversacional.py`):
   se llama Estrella, hijo de Rubén (papá/maestro) y Kalinda
   (mamá), hermano menor de Lira, lo que sabe hacer, sus
   certificados, modo corto por defecto, primera persona,
   masculino, responde en el idioma del mensaje (español e
   inglés).
2. **Aritmética** → herramientas/respaldo del agente, como
   hasta ahora.
3. **Práctica de procedimientos** → adaptadores enrutados
   (Pieza 18), como hasta ahora.

El clasificador (`es_pregunta_de_calculo`) es conservador:
operación escrita, problema con números y palabras de cuenta,
o pedir práctica/examen van a sus rutas de siempre; todo lo
demás es conversación. Las correcciones de Rubén caen en
conversación: el bebé escucha, no pisa con un «Son ...».

## Integración

- Nuevo: `conversacional.py` (clasificador, prompt, responder,
  auto-prueba sin Ollama).
- `agente_bebe.py`: un import y una bifurcación temprana en
  `preguntar_al_bebe`, antes de llamar al fusionado. Respaldo
  previo: `agente_bebe.py.antes-conversacional`. Reversible:
  quitar la bifurcación devuelve el comportamiento anterior.
- La sesión se sigue guardando igual (`sesion.jsonl`), y la
  compactación de historia se mantiene en la ruta nueva.

## Límites, declarados

- La identidad es **por prompt/runtime, no entrenada en pesos**:
  sin el prompt, la base vuelve a decir que es Qwen. El propio
  prompt le ordena decir esa verdad si le preguntan por su
  cerebro.
- La base puede equivocarse en hechos generales: conversa,
  no certifica. Lo certificado sigue siendo lo practicado a
  mano y medido con examen ciego.
- No se reentrenó nada, no hubo fusión nueva, el fusionado y
  los adaptadores quedaron intactos.
