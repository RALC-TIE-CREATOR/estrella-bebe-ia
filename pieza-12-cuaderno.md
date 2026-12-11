# Pieza 12 — cuaderno de pasos

## Por qué existe
El 2026-12-06, en vivo con Rubén, Estrella resolvió bien los 3
primeros pasos de un problema de 4 (5x12=60, 60-18=42, 2x9=18),
pero luego repitió pasos y se inventó "60 veces 3", llegando a
45 en vez de 15. Se perdió porque su memoria de trabajo, al
compactar, solo guarda la pregunta actual y la última respuesta:
los pasos que ya hizo se le borran.

## La decisión (Rubén y Kalinda, 2026-12-06)
¿Ampliar la memoria de trabajo, o cuaderno de pasos? El cuaderno
primero, y la memoria de trabajo más amplia después, acompañando.
Ampliar la memoria sola no basta: el modelo se pierde en medio de
mucho texto aunque tenga contexto grande. El cuaderno es orden
explícito, no memoria: anota "ya hice esto, me falta esto", y eso
no se poda ni se olvida. Es como TIE, que no se lleva todo en la
cabeza, se lleva en archivos y en el catálogo. Para un trabajo
como TIE, el cuaderno manda y la memoria de trabajo acompaña.

## Qué es
`cuaderno.py` guarda en `pasos.json` los pasos YA hechos de un
problema, cada uno con su valor calculado por Python, no con lo
que el modelo cree que dio.

## Funciones
- `abrir_cuaderno(pregunta)`: abre el cuaderno de una pregunta.
  Una pregunta nueva abre uno nuevo; "sigue" sigue en el mismo.
- `anotar_paso(texto, valor)`: anota un paso hecho. Si ese mismo
  paso (mismo texto, mismo valor) ya está, no se duplica y marca
  "repetido": True. Así no se repite.
- `ya_hecho(texto)`: True si ese paso ya está anotado.
- `cerrar_cuaderno(resultado_final)`: cierra el problema con su
  resultado; queda guardado como testigo.
- `texto_estado()`: lo que el agente pone en el sistema: "Cuaderno
  de pasos del problema actual (...): ya hiciste 5x12=60,
  60-18=42. No repitas esos pasos ni inventes otros: sigue con
  el siguiente paso que falta."

## Cosido en el agente
- Cada uso de herramienta anota su paso en el cuaderno (también
  el respaldo). Si el paso ya estaba, imprime "Cuaderno: ... ya
  estaba hecho, no se repite."
- El sistema incluye el estado del cuaderno en cada turno.
- Memoria de trabajo más amplia: `MAX_MENSAJES_TRABAJO` de 8 a
  12 en `compactar.py`, y el resumen de compactación ahora
  incluye el estado del cuaderno, para no perderlo al podar.

## Pruebas
`python3 cuaderno.py`: 3 OK en tu laptop — pasos con valor
comprobado, paso repetido no se duplica, estado legible para el
sistema. `python3 compactar.py` y `python3 agente_bebe.py prueba`:
superadas.

## Parche 2026-12-06 (segundo intento del problema de María)
Estrella volvió a fallar: sumó 60+18=78 en vez de 42+18=60, y
llegó a 19.5 en vez de 15. Dos fallos del cuaderno: (1) la
corrección de Rubén abría un cuaderno nuevo y vacío, perdiendo
el problema justo al corregirlo; (2) el modelo no usaba el
cuaderno para elegir el siguiente número. Arreglo: una corrección
no abre cuaderno nuevo, y el estado del cuaderno ahora dice
claro "El ÚLTIMO valor que tienes es X. El siguiente paso usa
ESE valor, no otro número de la charla." La corrección de Rubén
sí funcionó: Estrella escuchó, no la pisó el respaldo, y repitió
bien 42+18=60, 60/4=15. Pruebas de `cuaderno`, `agente` y
`compactar` superadas en tu laptop.

## Parche 2026-12-06 (pruebas en vivo, modo corto)
Un cuaderno viejo contaminaba un problema nuevo: `abrir_cuaderno()`
reutilizaba el cuaderno si la pregunta era la misma, aunque fuera
de otra charla, y el modelo llamaba a sumar(18,32)=50 en la
librería. Ahora: si la pregunta cambia, el viejo se cierra con su
último valor; si el viejo ya está cerrado, se empieza uno nuevo
aunque la pregunta sea la misma; `nuevo_cuaderno()` limpia al
empezar cada charla; y un paso ya hecho no se vuelve a ejecutar
(se usa su valor anotado). Nuevas funciones: `nuevo_cuaderno()`
y `valor_de_paso(texto)`.

## Qué sigue (pendiente, dicho por Rubén el mismo día)
- **Modo corto:** ahorita está bien que Estrella dé todo el
  desarrollo, porque estamos analizando cómo piensa. Luego hay
  que ponerle un modo en el que solo dé el resultado, y el
  desarrollo solo cuando se lo pidan ("explícame", "cómo lo
  hiciste").
- Probar el problema de María otra vez, con el cuaderno, y ver
  si llega a 15 sin repetirse ni inventarse pasos.
