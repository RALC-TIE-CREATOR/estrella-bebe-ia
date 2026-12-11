# Pieza 5 del Frankenstein — Juicio, la capa que decide

Para Rubén, en sencillo. Nada instalado en tu laptop, solo un archivo
para copiar cuando quieras. Esto es el diseño de
`niveles-de-memoria-diseno.md`, sección 2, ya convertido en código.

## Qué es

`juicio.py` es la capa que decide, arriba de todas las memorias.
El juicio no es un nivel más, es el que usa todas las memorias
para decidir cómo responder.

Sin juicio, la memoria es solo un archivo. Con juicio, la
memoria sirve para decidir.

## Las cuatro funciones

- **Reflexión — `reflexionar(episodio)`:** piensa por qué algo
  falló. No dice solo "falló", dice "falló porque...". Con el
  negativo grande: la cuenta no falló, falló la idea de que un
  resultado no puede ser negativo y grande. La lección solo se
  escribe si la verificación la confirma; sin verificación,
  queda pendiente.
- **Imaginación — `imaginar(accion)`:** simula antes de actuar.
  Genera tres formas de responder — directo, con herramienta,
  preguntando a Rubén — imagina qué pasaría con cada una, y
  elige la más segura.
- **Inventiva — `inventar(problema)`:** combina cosas que ya sabe
  en una forma nueva. Por ahora: restar es sumar al revés, para
  comprobar 87-74=13. En el código, la comprobación que devuelve
  es "74 + (87-74) = 87": deja la resta sin evaluar, no escribe
  el "74+13=87" concreto. Si no hay combinación conocida, no
  inventa una. Y se dispara con cualquier "-" en el texto que
  tenga 2 números, no solo con restas de verdad.
- **Criterio — `decidir(situacion)`:** decide cuándo confiar,
  cuándo verificar y cuándo preguntar. Es el que manda. En este
  orden: si hay sorpresa o no entiende, preguntar a Rubén; si
  ya está automatizado, responder directo; si el número es grande
  (100000 o más), verificar con la herramienta; si no, lo normal:
  usar la calculadora y no adivinar. Ojo: "ya está automatizado"
  no lo comprueba el juicio: solo lee un sí/no (`automatizado`)
  que le pasa quien llama. El "20 veces bien + examen de 50 con
  al menos 45 bien" solo aparece escrito en el motivo, no como
  comprobación.

Preguntar a Rubén no es debilidad, es aprendizaje.

## Reglas de esta pieza, para no inventar

- El juicio no llama al modelo: son reglas en Python, para que
  se puedan probar sin Ollama y sin gastar tokens.
- No cambia los pesos, no borra episodios, no borra reglas, no
  toca `sesion.jsonl`. Solo lee memorias y devuelve una decisión,
  con su motivo escrito.

## Ajustes 2026-12-05: qué memorias usa de verdad

El diseño §2 dice que el juicio "usa todas las memorias". En
el código, eso no es así todavía:

- ~~`reflexionar()`, `imaginar()` e `inventar()` no leen ningún
  archivo de memoria~~ — RESUELTO 2026-12-06 (punto 1 del 4):
  nuevo `leer_memorias(carpeta)` lee reglas, episodios,
  procedimientos y perfil. `reflexionar()` dice cuántas veces ya
  falló igual y si ya hay una regla que lo cubre (en vivo: 8
  veces con la llevada). `imaginar()` sabe si hay procedimiento
  para el tema. `inventar()` combina multiplicar y dividir para
  el área del triángulo. `decidir()` comprueba el certificado en
  sus memorias cuando le dan el tema, y pregunta a Rubén si el
  tema no está en ninguna regla ni certificado. Sin tema que
  comprobar, la bandera `automatizado` vale como antes.
  Verificado en vivo en tu laptop: 19 reglas, 715 episodios,
  2 procedimientos leídos.
- `reflexionar()` solo sabe diagnosticar dos casos: un resultado
  negativo, y la llevada/prestada. Cualquier otro fallo cae en
  "no está claro qué falló".
- La verificación también es frágil aquí: un texto como "no
  confirmado" contiene "confirm" y contaría como verificado,
  escribiendo la lección. El diseño dice "la verificación
  manda", pero el código no distingue confirmación de negación.
- Efecto lateral que el doc no decía: `decidir()` cambia un
  ajuste global de `memoria.py` para apuntar al perfil de la
  carpeta que se le pasa, y ese cambio queda en el proceso.
- La verificación manda, como en el episodio: resultado
  (objetivo), juicio_del_bebe (lo que el bebé cree) y
  verificación (examen / herramienta / Rubén).

## Funciones que trae

- `reflexionar(episodio)`
- `imaginar(accion)`
- `inventar(problema)`
- `decidir(situacion, carpeta)`

## Cómo se usa, en tu laptop

Copia `juicio.py` a tu carpeta local `Lira 2.0`, junto a
`sesion.py`, `memoria.py`, `consolidar.py`, `compactar.py`
y el agente v2.

O corre el archivo directamente para ver su auto-prueba:

```
python juicio.py
```

## Probado aquí, sin Ollama

La auto-prueba corre en una carpeta temporal, con el episodio
del negativo grande, una resta normal, un 2+2 automatizado,
una suma enorme y un problema nuevo:
- La reflexión separa la cuenta (bien) de la idea (falló).
- Sin verificación, la lección queda pendiente.
- La imaginación da 3 opciones y elige la herramienta, y con
  sorpresa elige preguntar.
- La inventiva combina restar con sumar al revés.
- Sin combinación conocida, no inventa una.
- El criterio decide directo, herramienta, verificar y
  preguntar, según el caso.
- `sesion.jsonl` quedó intacta, mismo hash antes y después.

La primera corrida de la prueba encontró un error de verdad:
la inventiva leía el guion de "87-74" como si -74 fuera un
número negativo, y la comprobación salía mal. Lo corregí
antes de entregártelo: ahora los operandos de una resta se
leen como positivos, y la prueba pasa.

## Lo que sigue

Después de esto viene el aprendizaje / LoRA (pieza 6):
entrenar el procedimiento en el LoRA, con examen ciego y
reversión. Primero sumar por dentro, como ya decidiste,
y solo después enseñar a usar la calculadora.
