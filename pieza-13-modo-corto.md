# Pieza 13: modo corto — el desarrollo solo cuando se lo piden

Pedido por Rubén el 2026-12-06: hoy Estrella da el desarrollo
completo siempre, y está bien mientras analizamos cómo piensa,
pero luego el desarrollo solo lo da cuando se lo soliciten.

## Regla
- Por defecto, MODO CORTO: responde solo con el resultado,
  sin explicar los pasos.
- El desarrollo solo cuando Rubén lo pide en ese turno:
  "explícame", "cómo lo hiciste", "desarrollo", "paso a paso",
  "detallado".
- Comandos "modo corto" y "modo largo" para cambiarlo, y queda
  guardado en `perfil.json` ("modo": "corto"/"largo"), para que
  no se pierda al cerrar la ventana.

## Cómo está hecho
- `identidad.py`: `leer_modo()` y `poner_modo(modo)` guardan el
  modo en la tarjeta "yo" de `perfil.json`.
- `agente_bebe.py`: `_pide_desarrollo(texto)` detecta si Rubén
  pide el desarrollo; el sistema dice "MODO CORTO: responde
  SOLO con el resultado"; si pide desarrollo o el modo guardado
  es largo, se añade un mensaje de sistema que pide explicar
  los pasos uno por uno.

## Prueba
- `python identidad.py` y `python agente_bebe.py prueba`:
  superadas en tu laptop.
- `_pide_desarrollo("explícame cómo lo hiciste")` es True;
  `_pide_desarrollo("¿cuánto es 2+3?")` es False; el modo se
  guarda y se lee bien ("corto" por defecto).

## Pruebas en vivo con el modelo real (2026-12-06, 3 rondas)
Probado con qwen3.5:4b en vivo, en una copia de la carpeta en
`/tmp/pruebas-estrella` (con un puente mínimo a la API de Ollama,
para no tocar la sesión real). Las 5 pruebas pasan:
1. Corto simple "¿cuánto es 27+15?" → "Son 42."
2. Corto, librería 3 pasos → "Son 576.", "Son 426.", "Son 71."
3. "explícame" → explica 576, 426, 71, en primera persona.
4. Primera persona: sin "Estrella ha encontrado" ni "Kalinda te
   está sonriendo".
5. A mano "¿cuánto es 27+15?" → 42 por columnas, sin calculadora.

## Fallos encontrados en las pruebas y arreglados
- **Ronda 1 — cuaderno viejo contamina un problema nuevo:** la
  copia traía el `pasos.json` de la sesión real, con la librería
  ya "hecha". `abrir_cuaderno()` reutilizaba ese cuaderno y el
  modelo llamaba a sumar(18,32)=50, luego restar(50,150)=-100,
  y el modo corto devolvía "Son 50." / "Son -100." como si
  fueran correctos. Arreglo: `abrir_cuaderno()` cierra el viejo
  (con su último valor) si la pregunta cambia, y si el viejo ya
  está cerrado empieza uno nuevo aunque la pregunta sea la
  misma; `nuevo_cuaderno()` limpia al empezar cada charla
  (`main()` lo llama tras `iniciar_sesion()`); y un paso ya
  hecho NO se vuelve a ejecutar: se usa su valor anotado y se
  le dice al modelo que siga con el siguiente.
- **Ronda 2 — la operación la elegía por la historia, no por el
  problema:** con 27+15 (sumar) antes en la historia, el modelo
  volvía a usar sumar en la librería. Arreglo: el sistema ahora
  dice cómo elegir la operación por la historia del problema
  ("N grupos con M cada uno" es multiplicar, "reparte entre N"
  es dividir, "regala, quita o pierde" es restar, "junta o
  agrega" es sumar); y un problema nuevo empieza con la historia
  limpia (en `preguntar_al_bebe()`). "sigue", las correcciones y
  "explícame" no limpian: siguen en el mismo problema.
- **Ronda 3 — a mano olvidaba la llevada:** "Yo hice: 32"
  (7+5=12, decenas 2+1=3, sin la llevada). El sistema de a mano
  decía "paso a paso" pero luego "solo con el resultado", y sin
  mostrar los pasos el modelo se saltaba la llevada. Arreglo:
  a mano responde PASO A PASO, mostrando cada columna y cada
  llevada, y termina con el resultado. (En la ronda 1, P5
  "pasaba" porque la historia ya tenía "Son 42." de P1: el
  modelo copiaba, no calculaba. La limpieza de historia dejó
  ver el fallo real.)

## Pendiente (notado 2026-12-06)
`perfil.json` dice `certificados: 6`, pero ya son 7: falta el
de multiplicar por columnas 20/20. `actualizar_yo()` todavía no
se llama cuando Estrella gana un certificado nuevo.
