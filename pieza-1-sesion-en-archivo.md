# Pieza 1 del Frankenstein — Sesión en archivo

Para Rubén, en sencillo. Nada instalado en tu laptop, solo archivos para copiar cuando quieras.

## Qué es

Es lo que dsh llama `ctx.sessions`: un registro solo de añadido.
Cada turno del bebé queda guardado, línea por línea, en un archivo
`sesion.jsonl`, para poder revisar después qué preguntó, qué
herramienta usó y qué respondió. Nunca se borra ni se reescribe
lo ya guardado, solo se añade al final.

## Qué archivos son

- `sesion.py` — el módulo nuevo, solo guarda. Funciones:
  `iniciar_sesion()`, `guardar(tipo, ...)`, `cerrar_sesion()`,
  `leer_sesion()`. Se comprobó con el agente v2: guarda 5 líneas
  correctas para un turno (inicio, usuario, herramienta, bebé, fin).
  Ojo: `sesion.py` no trae auto-prueba propia (`python sesion.py`
  no corre ninguna comprobación), a diferencia de las demás piezas.
  La fecha de cada evento se pone sola, en formato ISO con segundos.
- `agente_calculadora_v2.py` — tu agente de siempre, con la pieza 1
  cosida. Sintaxis verificada aquí. El agente original
  `agente_calculadora.py` quedó intacto, no se tocó.

## Cómo se usa, en tu laptop

Copia los dos archivos nuevos a tu carpeta local `Lira 2.0`,
junto al agente original, y corre como siempre:

```
python agente_calculadora_v2.py
```

Al salir con `salir`, queda en esa carpeta un archivo
`sesion.jsonl`, con una línea por evento, por ejemplo:

```
{"fecha": "2026-12-05T12:00:00", "tipo": "usuario", "texto": "¿cuánto es 5+7?"}
{"fecha": "...", "tipo": "herramienta", "nombre": "sumar", "argumentos": {"a": 5, "b": 7}, "resultado": 12}
{"fecha": "...", "tipo": "bebe", "texto": "Son 12."}
```

## Ajustes 2026-12-05

El agente cosido (`agente_bebe.py`, v3.6) también usa esta pieza:
guarda tu pregunta, la herramienta usada y su respuesta en
`sesion.jsonl`, en cada turno. `guardar()` acepta cualquier tipo
de evento y cualquier dato extra, no solo los del ejemplo. Y si
una línea del archivo sale corrupta, `leer_sesion()` no la salta:
da error. Eso está así en el código, no es un fallo que se haya
visto en vivo, pero conviene saberlo.

## Qué sigue

Pieza 2, según el orden que decidiste: memoria en 5 niveles
(`pieza-2-memoria.md`). La compactación es la pieza 4, no la 2:
antes va la memoria, y luego la consolidación, y la compactación
después, para no podar lo que la consolidación necesita.
