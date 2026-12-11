# Pieza 4 del Frankenstein — Compactación, podar el contexto sin borrar la memoria

Para Rubén, en sencillo. Nada instalado en tu laptop, solo un archivo
para copiar cuando quieras. Esto es el diseño de
`niveles-de-memoria-diseno.md`, sección 4, ya convertido en código.

## Qué es

`compactar.py` es la poda del bebé. Cuando la cabeza del momento
se llena, poda lo viejo de cada nivel según lo que ese nivel
necesita, sin borrar la memoria de verdad.

La regla de oro, del diseño: **podar el contexto de ahorita no
es borrar la memoria**. Lo que se poda de la cabeza del momento
ya está guardado en su nivel, o ya se convirtió en regla, o ya
quedó en `sesion.jsonl`. Si algo no está guardado en ningún
nivel, la compactación no lo toca.

Por eso va después de la consolidación, a propósito: si hubiera
ido antes, habría podado los episodios que la consolidación
necesitaba para extraer la regla.

## Cómo poda cada nivel

1. **Trabajo (nivel 1):** poda resultados viejos de herramientas
   y turnos viejos de esta charla, cuando ya no caben (más de 8
   mensajes, contando el de sistema). Deja un resumen corto en
   una línea, para seguir la charla, insertado como un mensaje
   de sistema. Guarda los 2 últimos mensajes que no son de
   sistema, por posición: si la charla termina en un mensaje de
   herramienta, o en dos mensajes tuyos seguidos, lo guardado
   no es exactamente "pregunta actual + última respuesta", es
   lo que esté al final. No toca ningún archivo: trabaja sobre
   la lista `mensajes` en memoria.
2. **Episódica (nivel 2):** no poda directamente. Los episodios
   crudos solo se borran en la consolidación, cuando ya se
   convirtieron en regla. Aquí solo cuenta cuántos hay pendientes
   y dice si toca dormir al bebé.
3. **Semántica (nivel 3):** no poda reglas. Ninguna regla se borra
   por vieja; solo se corrige si falla. Si dos reglas dicen lo
   mismo, se fusionan en una, con los ejemplos de las dos, y la
   segunda queda guardada como fusionada, no se esconde. Matiz
   honesto: la duplicada desaparece de `reglas.json`; de ella
   sobreviven su número, sus ejemplos y su texto solo si la
   primera no tenía ya un `regla_anterior`. Si la primera ya
   había sido corregida antes, el texto de la duplicada se
   pierde, y también sus usos, fallos y fecha.
4. **Procedimental (nivel 4):** no poda nada en los pesos. El LoRA
   no se poda, y el LoRA anterior (`lora_antes/`) tampoco. Solo
   quita pasos repetidos del texto del procedimiento.
5. **Relacional (nivel 5):** no poda nada. Ninguna ficha de persona
   se borra. Si un gusto cambió, se actualiza con
   `actualizar_perfil()`, no se resume ni se borra.

`sesion.jsonl`, el diario completo, no se toca nunca.

El resumen del nivel 1 no llama al modelo: es una plantilla en
Python (cuántos turnos, qué temas, qué herramienta se usó).
Compactar no gasta tokens.

## Funciones que trae

- `compactar_trabajo(mensajes)` — poda la charla en memoria.
- `compactar_episodica(carpeta)` — cuenta pendientes, no borra.
- `compactar_semantica(carpeta)` — fusiona reglas duplicadas.
- `compactar_procedimental(carpeta)` — quita pasos repetidos.
- `compactar_relacional(carpeta)` — cuenta fichas, no borra.
- `compactar(mensajes, carpeta)` — corre los 5 niveles, uno por uno.

## Cómo se usa, en tu laptop

Copia `compactar.py` a tu carpeta local `Lira 2.0`, junto a
`sesion.py`, `memoria.py`, `consolidar.py` y el agente v2.

O corre el archivo directamente para ver su auto-prueba:

```
python compactar.py
```

## Probado aquí, sin Ollama

La auto-prueba corre en una carpeta temporal, con una charla
larga, una regla duplicada, un procedimiento con un paso
repetido y la ficha de Rubén:
- El trabajo podó 15 mensajes viejos y guardó la pregunta
  actual (87-74) y la última respuesta (13).
- Una charla corta no se poda.
- La episódica no borró nada y contó 1 pendiente.
- La semántica fusionó la regla duplicada, con los ejemplos
  de las dos.
- La procedimental quitó 1 paso repetido y dejó el LoRA intacto.
- La relacional no borró fichas.
- `sesion.jsonl` quedó intacta, mismo hash antes y después.

## Ajustes 2026-12-05

Revisado contra el código actual: el doc describe bien los 5
niveles y su auto-prueba sigue pasando. Tres matices que el doc
no decía y ahora sí:

- `compactar(mensajes=None, ...)` corre solo 4 niveles: salta
  el nivel 1, porque no hay charla en memoria que podar.
- El resumen del nivel 1 incluye íntegro el contenido de la
  última herramienta: si ese resultado es largo, el "resumen
  corto en una línea" deja de ser corto.
- La episódica cuenta pendientes con el mismo criterio frágil
  que el sueño: cualquier verificación que contenga "confirm"
  o "verificad" cuenta como verificada.

RESUELTO 2026-12-06 (punto 4 del 4): el nivel 4 ya resume los
procedimientos largos. Con más de 6 pasos, agrupa los pasos
seguidos con la misma acción ("Suma las unidades / decenas /
centenas" -> "Suma, columna por columna, de derecha a
izquierda"), sin modelo y sin tokens. El original queda en
`pasos_originales`, con `resumido: True` y fecha, y no se vuelve
a resumir. Verificado en tu laptop: un procedimiento de prueba
de 7 pasos quedó en 2, con el original guardado. Los
procedimientos reales (resta 3 pasos, suma 2 pasos) ya son
cortos, así que no se resumió ninguno.

## Lo que sigue

Después de esto viene el juicio (`juicio.py`): reflexión,
imaginación, inventiva y criterio, usando todas las memorias.
