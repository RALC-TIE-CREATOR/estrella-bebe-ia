# Pieza 10: problemas en varios pasos — Gemini le enseña a descomponer

El bebé ya sabe sumar, restar, multiplicar y dividir por
separado, pero en un problema en varios pasos se saltó el
paso del medio (Juan: 5x8=40, luego 40+12=52, en vez de
40-6=34 y luego 34+12=46). Eso es un tema nuevo: resolver
problemas en varios pasos.

## Cómo se enseña

Gemini, como maestra, le trae problemas con historia, con
sus pasos escritos y su respuesta final:

```json
{"pregunta": "Juan tiene 5 bolsas con 8 canicas cada una, pierde 6, y luego compra 12 más, ¿cuántas canicas tiene ahora?",
 "pasos": ["5x8=40", "40-6=34", "34+12=46"],
 "respuesta": 46}
```

Python comprueba cada paso con la calculadora de verdad, y
el último paso tiene que dar la respuesta final. Si un paso
está mal calculado, ese problema se descarta.

Límite honesto, y más preciso que antes: Python comprueba la
aritmética de los pasos, no si Gemini se saltó un paso en la
historia. Y además, la comprobación solo mira el lado
izquierdo de cada paso y solo compara el ÚLTIMO paso con la
respuesta: un paso intermedio con el resultado escrito mal
(por ejemplo "5x8=41") pasa si los pasos siguientes parten del
número correcto, y tampoco se comprueba que un paso parta del
resultado del paso anterior. Solo se detectan: un paso que no
se puede calcular o una división no exacta, o que el último
paso calculado no dé la respuesta. Si Gemini escribe pasos que
suman bien pero no corresponden a la historia, eso solo lo ve
Rubén a mano.

Otros dos detalles del código: cada paso solo admite una
operación con enteros, sin paréntesis ni decimales; y el
repaso de los fallos solo vive en memoria dentro de una
llamada a `aprender_solo()`, no se guarda en disco.

## Cómo practica el bebé

En `aprender_solo.py`, el bebé resuelve paso a paso, un paso
por línea, sin saltarse ninguno, y termina con el número
final. La corrección toma el ÚLTIMO número que dice, no
todos los dígitos juntos.

## Comando

```
aprende a resolver problemas en varios pasos
```

Si aprueba 20 bien, se gana su certificado de problemas.

## Corrección 2026-12-05: sigue solo hasta aprender, y aprende de sus errores

En vivo, el bebé hizo 18, 17, 18, 19 bien, en 4 lecciones,
y nunca llegó a 20. El problema era el diseño: con 4
lecciones solo hay 20 ejercicios, y un solo fallo ya hacía
imposible llegar a 20 bien. Cada intento nuevo empezaba
desde cero, sin aprender de lo que falló.

Corregido en `aprender_solo.py`:

- `MAX_LECCIONES` pasa de 4 a 10: hay 50 ejercicios nuevos
  como máximo para llegar a 20 bien, y el bebé sigue solo
  hasta aprender, sin que Rubén le diga "inténtalo de nuevo".
  (Los intentos totales pueden pasar de 50, porque los de
  repaso se vuelven a contar, y un reintento acertado suma
  a "bien".)
- Los ejercicios que falla se guardan en repaso, y se
  vuelven a practicar en la siguiente lección, antes que
  los nuevos, con los pasos correctos en el episodio.

En vivo, 2026-12-05: "aprende a resolver problemas en varios
pasos" → 20 bien, 8 mal, en 5 lecciones, se durmió solo,
1 regla nueva, certificado de resolver problemas en varios
pasos: 20/28. Sexto certificado del bebé.
