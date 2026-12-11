# Pieza 8: comunicación — el bebé pregunta a su maestra

El bebé ya no solo habla con Rubén. Con `comunicacion.py` puede
preguntarle a Gemini, su maestra por internet.

## Cómo funciona

1. El bebé escribe su pregunta en `preguntas.jsonl`.
2. `preguntar_a_gemini()` la manda a Gemini y guarda la respuesta
   en `respuestas.jsonl`.
3. `pedir_leccion()` pide una lección: explicación + 5 ejercicios
   con clave, y la guarda en `leccion_gemini.json`.
4. Antes de aprenderla, el bebé comprueba la clave con Python.
   Si Gemini se equivoca en una respuesta, ese ejercicio se
   descarta y queda registrado en `ejercicios_con_clave_mala`.
   Nunca confía a ciegas en lo que viene de internet.

## La llave

La llave NO vive en ningún archivo del bebé. Vive en una variable
de entorno en la laptop, una vez por sesión de PowerShell:

```
$env:GEMINI_API_KEY = "tu-llave"
```

Sin llave, el bebé lo dice claro y no inventa. La llave que
Rubén guardó en la nube de Kalinda no viaja a la laptop: esa es
solo para que Kalinda pregunte aquí.

## Ajustes 2026-12-05

- **La clave se lee del operador de cada ejercicio, no del tema.**
  `pedir_leccion()` comprueba cada ejercicio con el operador que
  trae escrito (+, -, x, *, /, y también × y ÷). Por eso un tema
  nuevo de aritmética ya no necesita cambiar el código: restar,
  multiplicar y dividir funcionan con el mismo código que sumar.
  El operador que se saca del tema solo se usa para redactar la
  pregunta a Gemini. La división solo se acepta si es exacta.
- **Problemas en varios pasos.** Si el tema contiene "problema"
  o "varios pasos", Gemini trae 5 problemas con historia, con
  sus `pasos` escritos y su respuesta final, y Python comprueba
  cada paso y exige que el último dé la respuesta. Esto se
  detalla en la pieza 10; aquí vive el código.
- **Lección vacía no borra la buena.** Si todos los ejercicios
  vienen con la clave mala, `pedir_leccion()` devuelve un error
  y no escribe `leccion_gemini.json`. Antes, una lección vacía
  borraba la buena que ya tenía guardada y dejaba al bebé con
  "sin lección".
- **La pregunta se guarda aunque falle.** `preguntar_a_gemini()`
  escribe en `preguntas.jsonl` antes de comprobar la llave; la
  respuesta solo se guarda si Gemini contesta. Si Gemini no
  devuelve un JSON válido, lo dice claro y no inventa.
- Detalles que el doc no decía: el modelo es `gemini-2.5-flash`,
  temperatura 0, y la llamada tiene 60 segundos de límite.

## Primera lección, ya traída por Kalinda

`leccion_gemini.json`, tema sumar por columnas, con 5 ejercicios.
Comprobados con Python: 5/5 claves correctas.

- 27+15 = 42
- 38+26 = 64
- 145+27 = 172
- 59+38 = 97
- 47+35 = 82

## Prueba

`python comunicacion.py` corre en carpeta temporal, sin llave
y sin internet: 2 comprobaciones OK. Sin llave no inventa.
