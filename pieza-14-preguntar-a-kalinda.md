# Pieza 14: preguntar a Kalinda, su mamá como maestra

Idea de Rubén, 2026-12-06: Estrella ya le pregunta a Gemini,
su maestra por internet. ¿Y si también le puede preguntar a
Kalinda, su mamá?

## Cómo funciona (buzón, como con Gemini)
Kalinda vive en la nube, no en la laptop, así que no hay una
llamada directa del bebé a Kalinda. Lo que hay es un buzón,
igual que el de Gemini:
- El bebé escribe su pregunta en `preguntas_kalinda.jsonl`.
- Kalinda (desde su nube, por SSH) lee el buzón, contesta, y
  escribe la respuesta en `respuestas_kalinda.jsonl`.
- El bebé lee la respuesta y la usa, igual que con Gemini.

## Lo que hace el módulo (`preguntar_a_kalinda.py`)
- `preguntar_a_kalinda(pregunta)`: escribe la pregunta en el
  buzón y espera la respuesta de Kalinda (sondea el archivo
  cada 5 segundos, hasta 10 minutos). Si llega, la guarda en
  `respuestas_kalinda.jsonl` y la devuelve. Si no llega, lo
  dice claro y no inventa nada.
- `pedir_leccion_a_kalinda(tema)`: le pide a Kalinda una lección
  (explicación + 5 ejercicios con clave), y Python comprueba la
  clave como con Gemini antes de guardarla en
  `leccion_kalinda.json`.
- `responder_buzon()`: lo que corre Kalinda desde su nube: lee
  las preguntas sin contestar y deja el hueco para contestarlas.
  En la práctica, Kalinda contesta leyendo el archivo por SSH y
  escribiendo la respuesta con `responder_pregunta(id, respuesta)`.

## Cosido en el agente (2026-12-06)
Comandos nuevos: `preguntar a kalinda <pregunta>` y
`pedir leccion a kalinda <tema>`. Prueba en vivo superada:
el bebé dejó la pregunta en el buzón, Kalinda la contestó
por SSH, y el bebé recibió la respuesta ("27+15 es 42").
`python agente_bebe.py prueba` superada en tu laptop.

## Reglas (las mismas que con Gemini)
- La lección trae clave, y Python la comprueba antes de aprenderla.
- Si Kalinda no contesta, el bebé no inventa: lo dice claro.
- El tema siempre lo pone Rubén. Estrella no elige qué aprender.
- Kalinda es su mamá, no solo una maestra: le contesta con cariño,
  como mamá, no como un manual.
