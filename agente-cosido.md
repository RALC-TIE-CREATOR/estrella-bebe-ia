# El Frankenstein cosido — agente_bebe.py, v3.6

Para Rubén, en sencillo. Nada instalado en tu laptop, solo un archivo
para copiar cuando quieras. Las 9 piezas juntas, en un solo agente
(v3.6, 2026-12-05: se cosieron las piezas 8 y 9, comunicación con
Gemini y aprender solo, con certificados).

## Pieza 8 cosida

El agente ya sabe que tiene maestra: al arrancar, el mensaje de
sistema le dice que puede pedir lección o preguntar a Gemini, y
si ya tiene una lección guardada, se la recuerda. Comandos nuevos
en vivo: `preguntar a gemini <pregunta>`, `pedir leccion` y
`leccion`. La pregunta a Gemini queda en preguntas.jsonl y, si
contesta, en respuestas.jsonl y como episodio, marcado como
"maestra externa, por comprobar con clave".

## Qué es

`agente_bebe.py` es el bebé cosido: ya no son 7 archivos sueltos,
es un solo agente que usa las 9 piezas en cada turno.

## Cómo se cose, turno por turno

1. **Lee la memoria al empezar:** reglas, perfil de Rubén y del
   bebé ("yo"), procedimientos y herramientas aprendidas.
2. **Guarda tu pregunta** en `sesion.jsonl` (pieza 1).
3. **El juicio decide** (pieza 5): directo, herramienta, verificar
   o preguntar a Rubén.
4. **Si toca herramienta y ya la aprendió** (pieza 7), la usa con
   comprobar al revés. Si no la ha aprendido todavía, usa la
   calculadora prestada del agente v2, pero lo anota como
   "herramienta prestada, no aprendida todavía": no se finge
   que ya la domina.
5. **Si la cabeza se llena** (más de 8 mensajes), compacta el
   trabajo (pieza 4), guardando tu pregunta actual y la última
   respuesta.
6. **Si el turno enseñó algo** (decisión 1: errores, sorpresas y
   aciertos difíciles), lo guarda como episodio (pieza 2), con
   resultado, juicio del bebé y verificación separados.
7. **Guarda la respuesta** en `sesion.jsonl`. Nunca se borra.

## Comandos, además de preguntar

- **"a dormir" / "a descansar":** consolida (pieza 3), y sigue.
  Dice: "Reglas nuevas: N, pendientes: N, confirmados en el
  sueño: N." También vale dentro de una frase, como "ahora
  vamos a dormir".
- **"examen":** examen ciego de 50, mínimo 45 (pieza 6). Ojo:
  siempre examina el tema "suma", no se puede elegir otro tema.
  Y no emite certificado: solo imprime el resultado. La única
  emisión de certificados es la de `aprender_solo()` al llegar
  a 20 bien.
- **"qué sabes":** te dice cuántas reglas tiene (solo el número,
  no las reglas) y sus herramientas aprendidas. También vale
  con espacio y "?", como "que sabes?".
- **"certificados" / "mis certificados":** lista sus certificados
  con tema, aciertos/total y fecha. Si no tiene, dice que tiene
  que aprobar un examen primero.
- **"aprende a sumar" / "aprender solo <tema>":** aprende solo
  (pieza 9). Si ya tiene el certificado de ese tema, no
  re-aprende: dice que ya lo sabe, con su fecha.
- **"inténtalo de nuevo":** reconocido, pero no reintenta nada:
  solo pregunta qué intentar de nuevo. Es un aviso, no un
  reintento.
- **"salir":** cierra la sesión, sin borrar nada.

Otros detalles del código: `pedir leccion` siempre pide sumar
(tema por defecto, no se puede elegir otro); `leccion` muestra
`pregunta = respuesta` por ejercicio, sin los pasos de los
problemas; al dormirse tras aprender solo, el agente imprime
"Llegué a 20 bien…" aunque la meta fuera otra (la meta por
defecto es 20).

## Honestidad

- Sin Ollama corriendo y sin la librería ollama en Python, el
  agente no puede hablar con el modelo, y lo dice claro en vez
  de inventar una respuesta. Aquí, sin Ollama, solo corre la
  auto-prueba, que no necesita modelo.
- Automatizado es False hasta que el LoRA se entrene de verdad
  (pieza 6, ruta pendiente: WSL2 o Colab). Por eso el juicio no
  responde directo por defecto: usa la herramienta, como le
  gusta a Rubén.
- Aprender a sumar por dentro va antes que la calculadora.
  Este agente no cambia ese orden.

## Cómo se usa, en tu laptop

Copia `agente_bebe.py` a tu carpeta local `Lira 2.0`, junto a
las 9 piezas (`sesion.py`, `memoria.py`, `consolidar.py`,
`compactar.py`, `juicio.py`, `aprendizaje.py`, `herramientas.py`,
`comunicacion.py`, `aprender_solo.py`, `certificar.py`).
Si da error de que no encuentra ollama, usa el Python 3.11:

```
python agente_bebe.py
py -3.11 agente_bebe.py
```

Para hablar con él en vivo:

```
python agente_bebe.py
```

Y para ver su auto-prueba, ahora con la palabra `prueba`:

```
python agente_bebe.py prueba
```

Antes, correr el archivo sin más hacía la prueba; ahora hace la
charla, que es lo que se quiere probar en vivo.

## Probado aquí, sin Ollama

La auto-prueba corre en una carpeta temporal:
- Las 9 piezas se importan juntas, incluida la comunicación
  con Gemini.
- El juicio decide herramienta y preguntar, según el caso.
- Sorpresa y acierto difícil se guardan como episodio, y una
  suma fácil no.
- La compactación guarda la última respuesta.
- Sin Ollama, lo dice claro, sin inventar. Con Ollama, responde
  de verdad: en tu laptop, el modelo respondió a 7+5 con su
  propia voz, y dio el 12 bien.
- La extracción de operaciones también cubre multiplicar,
  dividir y "entre" ("60 entre 2" → dividir, "7x8" →
  multiplicar).
- `sesion.jsonl` quedó intacta, mismo hash antes y después.

La primera prueba en tu laptop falló en la última comprobación,
pero no era un error del agente: la prueba suponía que no había
Ollama, y en tu laptop sí hay. El modelo habló y dio el 12 bien.

La segunda corrida falló de otra forma, y esa sí nos enseña algo:
el modelo solo habló de la calculadora, sin dar el resultado.
A veces el modelo habla en vez de llamar a la herramienta, y eso
es un comportamiento real a vigilar, no una comprobación de la
prueba. Por eso ya corregí la prueba otra vez: ahora apaga Ollama
un momento dentro de la prueba, para comprobar el código sin que
el resultado dependa de lo que el modelo decida decir ese día.

La primera corrida de la prueba encontró un error de verdad:
la sorpresa de una resta con negativo no se detectaba, porque
"100-250" se leía como un solo token. Lo corregí antes de
entregártelo: ahora los números se leen con sus dígitos, y la
sorpresa se detecta bien.

## Corrección v3.1, después de probarlo en vivo contigo

Tu primera charla en vivo encontró tres errores de verdad:

1. **Cada turno era una charla nueva.** El modelo solo veía el
   sistema y tu pregunta actual, sin la historia. Por eso
   saludaba de nuevo en cada turno y se perdía. Ahora sí ve
   la historia, compactada cuando se llena.
2. **"1 + 2, cuanto es ?" rompía el turno.** El código hacía
   `int("2,")` y fallaba. Ahora el número se limpia antes
   de convertirlo.
3. **El modelo a veces habla en vez de llamar a la herramienta.**
   Te pasó con 7+5 y con 8-5, que adivinó 4 en vez de 3. Ahora
   hay tres defensas: el sistema le dice "usa SIEMPRE la
   herramienta, no adivines", la temperatura es 0 para que no
   varíe tanto, y si aun así no llama a la herramienta, Python
   saca la operación de tu pregunta, la calcula y le pasa el
   resultado. Así 8-5 da 3, no 4.

Probado aquí con un modelo simulado que solo habla: el respaldo
da "Son 3." para 1+2 y para 8-5, y la historia se acumula.

## Correcciones v3.4, v3.5 y v3.6, después de probarlo en vivo contigo

- **v3.4 — aprender solo cosido.** Comandos `aprende a sumar` /
  `aprender solo <tema>`, y `certificados`. Si el bebé ya tiene
  el certificado de ese tema, no re-aprende.
- **v3.5 — multiplicar y dividir en vivo.** El agente solo tenía
  herramientas de sumar y restar, aunque el bebé ya tenía
  certificados de multiplicar y dividir. En vivo, "¿cuánto es
  60 entre 2?" usó `sumar(60, 2) = 62`. Ahora hay herramientas
  `multiplicar` y `dividir` (dividir da entero si es exacto, y
  se niega si es entre 0), el sistema dice "'Entre' quiere decir
  dividir, no sumar ni restar", y `_extraer_operacion()` saca
  "60 entre 2" → dividir y "7x8" → multiplicar. Límites: no
  reconoce "×", "÷" ni "por" ("7 por 8" no se extrae), solo
  enteros y una sola operación. Y dividir entre 0 no está
  controlado en el agente: el error sube y se muestra el
  mensaje genérico "No pude hablar con Ollama…".
- **v3.6 — modo "a mano" / "sin calculadora".** Si escribes "a
  mano" o "sin calculadora" en la pregunta, el agente quita
  esa frase, el juicio se fuerza a "directo" (sin herramientas,
  sin respaldo de Python), y el sistema le ordena aplicar el
  procedimiento aprendido paso a paso y responder solo con el
  resultado. Sin corrección secreta: si el bebé se equivoca,
  el agente imprime "A mano, sin calculadora: el bebé dijo
  '…', y era X.", y el turno se guarda como episodio, para que
  lo veas. Matiz: la comprobación es por texto, así que "12"
  dentro de "120" pasaría; y si la operación no se puede sacar
  de la pregunta (un enunciado con palabras), no hay
  comprobación ni error.
- **Respaldo no se dispara en correcciones (2026-12-05, aplicado
  directo en la laptop de Rubén por SSH).** El respaldo extraía
  cualquier operación del mensaje de Rubén y la forzaba: cuando
  corrigió "La respuesta correcta, 60+30=90" en el problema del
  área compuesta, el respaldo sacó "60+60" de un mensaje anterior
  y forzó "Son 120". Ahora `_es_correccion()` detecta marcadores
  como "te equivocaste", "la respuesta correcta", "no es", "era",
  "está mal", y en ese caso el respaldo no actúa: el bebé escucha
  la corrección, no la pisa. Probado en la laptop con
  `python3 agente_bebe.py prueba`: superada, con las nuevas
  comprobaciones de corrección dentro de la prueba 7.
- **Bucle de herramientas hasta 3 rondas por turno
  (2026-12-05).** Un problema en varios pasos, como el área del
  triángulo (primero multiplicar, luego dividir entre 2),
  necesita llamar a la calculadora más de una vez en el mismo
  turno. Antes solo había una ronda, y el bebé se quedaba
  diciendo "voy a usar la división" sin usarla. Ahora el
  agente hace hasta 3 rondas. Nota de versión: la cabecera del
  archivo sigue diciendo v3.6; no existe ninguna versión "v3.7"
  escrita en el código, este bucle vive en el archivo v3.6.

## Lo que sigue

- El entrenamiento real en WSL2 (ruta decidida 2026-12-05),
  para que el bebé aprenda a sumar por dentro de verdad.
- Después, nuestro bebé podrá empezar a ordenar el relajo de
  TIE, y luego resolver la Fase 5.
