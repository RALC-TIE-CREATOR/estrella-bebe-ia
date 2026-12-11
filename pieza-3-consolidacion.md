# Pieza 3 del Frankenstein — Consolidación / el sueño

Para Rubén, en sencillo. Nada instalado en tu laptop, solo un archivo
para copiar cuando quieras. Esto es el diseño de
`niveles-de-memoria-diseno.md`, sección 3, ya convertido en código.

## Qué es

`consolidar.py` es el sueño del bebé. De noche, repasa lo que le
enseñó el día, lo convierte en regla solo si pasa un examen con
clave, y borra el episodio crudo guardando 2 o 3 ejemplos difíciles
como testigos. `sesion.jsonl`, el diario completo, no se toca nunca.

## Cómo funciona el sueño, paso a paso

1. **Solo cuando tú lo mandes.** No corre sola mientras se platica.
   Se llama con modo `"a_dormir"` o `"a_descansar"`, o en standby.
   Si se llama de otra forma, se niega. ¿Por qué? Porque consolidar
   puede gastar tokens, y un usuario no quiere gastarlos así como así.
2. **Elige qué repasar.** Ordena los episodios por prioridad
   ZenBrain (0.3 accesos + 0.3 emoción + 0.2 recencia + 0.2
   inestabilidad), máximo 20 por ciclo. Los más usados, los que más
   emocionaron y los más recientes van primero.
3. **Confirma los pendientes en el sueño (§7.4, añadido
   2026-12-05).** Antes de agrupar, el sueño vuelve a resolver
   cada episodio pendiente, con la clave de Python: si trae una
   operación como 27+15, o unos pasos como 5x8=40, 40-6=34, y el
   resultado que guardó el bebé coincide con la clave, se marca
   "confirmado: sueño" y ya puede promover una regla. Si no
   coincide, o no se puede calcular, se queda pendiente, no se
   borra y no se inventa una confirmación. Esto no gasta tokens
   de API: la clave es Python.
4. **Agrupa por tema.** Errores de suma, sorpresas con negativos,
   aciertos difíciles. Solo los episodios con verificación
   confirmada pueden promover una regla; los sin verificar quedan
   pendientes, no se borran. El tema se adivina así: si el
   episodio trae campo `tema`, se usa; si no, por el texto
   ("negativ" → resta con negativo, "-" → resta normal,
   "+" → suma con llevada, resto → suma simple).
5. **Examina con clave.** Genera 20 ejercicios nuevos, con números
   que el bebé nunca vio, y la clave es la aritmética de Python,
   no el modelo. Como el libro de cálculo: haces el ejercicio y
   luego buscas en los resultados si salió bien. Mínimo 18 de 20
   para pasar. Con honestidad: este examen comprueba la función
   plantilla del tema contra la misma aritmética de Python con
   la que se genera la clave, así que pasa por construcción;
   nunca se examina al modelo bebé. La comprobación en vivo con
   el modelo es un paso aparte, después.
6. **Si pasa:** guarda la regla en `reglas.json` y el procedimiento
   en `procedimientos.json`, y programa la próxima revisión con
   FSRS en `revision.json`.
7. **Si no pasa:** no se borra nada, y los episodios quedan
   pendientes para mañana. RESUELTO 2026-12-06 (punto 3 del 4):
   la candidata queda guardada como borrador en `borradores.json`
   (tema, regla candidata, resultado del examen con sus fallos,
   fecha, intentos), con `guardar_borrador()` / `listar_borradores()`
   / `descartar_borrador()` en consolidar.py. Si el mismo tema
   vuelve a fallar, el borrador se actualiza, no se duplica. No es
   una regla: no entra en reglas.json y el bebé no la usa. El
   agente, al dormir, dice cuántos borradores hay en total.
8. **Olvido por diseño:** los episodios crudos de ese grupo se
   borran de `episodios.jsonl`, dejando 2 o 3 ejemplos difíciles
   como testigos. Los episodios que no entraron en los 20
   primeros del ciclo ni se miran: quedan intactos para el
   próximo sueño.

## Qué toma de ZenBrain y qué NO copia

**Toma, solo las matemáticas portables y verificadas:**
- La prioridad del sueño (0.3 / 0.3 / 0.2 / 0.2, máximo 20).
- FSRS / Ebbinghaus: R = exp(-t/S), para programar la próxima revisión.
- Hebbian puro: fortalecer y decaer, para la fuerza de una regla.

**NO copia, a propósito:**
- Ni los componentes PMA (privados, y varios no funcionaban en
  producción según el propio paper v9).
- Ni la propagación bayesiana, ni el sueño con RL.
- Ni las cifras de +37% / -47,4%: eran de SIMULACIÓN con datos
  sintéticos, no medidas reales. Aquí no se promete ningún porcentaje.
- Ni el enrutado por confianza > 0.9, ni el fallback que devuelve
  filas con score 0 como si fueran relevantes.

**Lo que ZenBrain no tiene y nosotros sí:** juicio y confirmación
con clave. Cada episodio separa resultado (objetivo),
juicio_del_bebe (lo que el bebé cree) y verificación (examen /
herramienta / Rubén, que es la que manda). `que_enseno` solo se
escribe después de la verificación.

## Las 3 decisiones ya cocidas aquí

1. Qué cuenta como "me enseñó algo": por defecto errores,
   sorpresas y aciertos difíciles; C solo momentáneamente, como
   configuración, para enseñar algo específico.
2. Automatizar: 20 veces bien, examen de 50 números nuevos con al
   menos 45 bien. Eso vive en `verificar_automatizacion()`, aparte
   de promover una regla (20 ejercicios, mínimo 18).
3. Cuándo corre el sueño: solo en standby o con "a dormir" /
   "a descansar", nunca gastando tokens sin querer.

## Cómo se usa, en tu laptop

Copia `consolidar.py` a tu carpeta local `Lira 2.0`, junto a
`sesion.py`, `memoria.py` y el agente v2. Para dormir al bebé,
en Python:

```
from consolidar import consolidar
consolidar(modo="a_dormir")
```

O corre el archivo directamente para ver su auto-prueba:

```
python consolidar.py
```

## Probado aquí, sin Ollama

La auto-prueba corre en una carpeta temporal, con el episodio del
negativo grande (587965482 - 5487931875 = -4899966393):
- El modo "charlando" se rechaza, no corre mientras se platica.
- La regla del negativo se promueve tras un examen 20/20.
- `reglas.json` y `procedimientos.json` se guardan bien.
- Quedan los testigos; el episodio 7+5, que entró sin verificar,
  se confirma en el sueño con la clave y también se promueve
  (la frase anterior de este doc, "el episodio sin verificar,
  pendiente", ya no describe lo que hace su propia auto-prueba).
- `sesion.jsonl` queda intacta, mismo hash antes y después.
- FSRS y Hebbian puros correctos; automatización 50/50.
- `preparar_entrenamiento_lora()` es solo un stub: deja el
  marcador `lora_antes/` y dice "pendiente", no entrena nada.

## Ajustes 2026-12-05: el sueño ya no repite la misma regla

En vivo, "a dormir" dos veces seguidas daba 1 regla nueva cada
vez, y los pendientes no bajaban. El fallo era que los testigos
ya consolidados se volvían a promover en cada sueño. Corregido
en `consolidar.py`: los testigos se marcan `consolidado=True`
y el siguiente sueño los aparta y no los vuelve a convertir en
regla. El sueño ya es idempotente: probado en vivo, el segundo
"a dormir" da 0 reglas nuevas. El agente ahora lo dice así:
"Dormí un rato. Reglas nuevas: N, pendientes: N, confirmados
en el sueño: N."

Dos límites honestos que quedan, verificados en el código:

- **"Confirmado" se detecta por una palabra.** El sueño acepta
  como verificado cualquier verificación que contenga "confirm"
  o "verificad". Un texto como "sin confirmar" también pasaría
  por verificado, sin re-comprobarse nunca.
- **La señal de poda de Hebbian no se usa.** El código dice que
  una fuerza por debajo de 0.1 es señal de poda, pero nada poda
  por eso.

## Lo que sigue

Después de esto viene la compactación (`compactar.py`), que ya sabe
qué podar en cada nivel, y luego el juicio (`juicio.py`).
