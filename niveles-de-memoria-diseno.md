# Los niveles de memoria del bebé IA — diseño

Para Rubén, en sencillo. Nada instalado en tu laptop, solo diseño.
Esto viene ANTES de la compactación, por decisión tuya: primero
sabemos qué guarda cada nivel, y después la compactación poda
cada nivel según lo que ese nivel necesita. Al revés, la
compactación podaría a ciegas y luego habría que rehacerla.

Esto construye sobre dos documentos que ya tienes:
- `memoria-y-pesos.md`: la tabla de los 5 niveles + juicio, y la
  idea central de que los pesos solo cambian en entrenamiento.
- `dsh-a-nuestro-runtime-mapa.md`: el mapa de dsh a nuestro
  Python. Su orden original era 1 sesión, 2 compactación,
  3 memoria. Ese orden queda CAMBIADO: ahora es 1 sesión
  (ya hecha), 2 memoria, 3 consolidación, 4 compactación.
  La razón está en la sección 4.

Estado actual: el agente `agente_calculadora_v2.py` con
`sesion.py` ya guarda cada turno en `sesion.jsonl`, solo
añadiendo, nunca borrando. Ese archivo es el archivo crudo,
el diario completo. La memoria que diseñamos aquí NO lo toca:
lo lee, y guarda aparte solo lo que enseñó algo.

## 1. Los 5 niveles, uno por uno

### Nivel 1 — Memoria de trabajo / corto plazo

- **Qué guarda exactamente:** solo lo que está pasando ahorita
  en esta charla: tu última pregunta, lo que el bebé acaba de
  responder, y qué herramienta usó. Nada más.
- **En qué archivo/formato vive:** en ningún archivo. Vive en
  la memoria del agente mientras corre, en la lista `mensajes`
  que ya tiene `preguntar_al_bebe()`. Cuando el agente se cierra,
  se acabó.
- **Cuándo se lee:** en cada turno, para armar la pregunta al
  modelo. Es lo que el modelo "ve" ahorita.
- **Cuándo se escribe:** en cada turno, al añadir tu pregunta y
  su respuesta.
- **Cuándo se borra o se actualiza:** al cambiar de tema, o al
  salir. No se guarda nada de aquí para mañana. Si algo de aquí
  enseñó algo, se copia al nivel 2 antes de borrarse, no se
  queda aquí.
- **Ejemplo con sumar:** le preguntas "¿cuánto es 7+5?".
  Mientras responde, tiene en la cabeza: tu pregunta, la llamada
  `sumar(a=7, b=5) = 12` y su respuesta "son 12". Al preguntarle
  otra cosa, eso ya no está en la cabeza, solo quedó en
  `sesion.jsonl`.

### Nivel 2 — Memoria episódica: solo lo que enseñó algo

- **Qué guarda exactamente:** episodios, uno por línea, solo los
  que enseñaron algo. Un episodio no es todo el turno: es el
  resumen de lo que pasó y qué se aprendió. Cada episodio tiene:
  fecha, objetivo del día, pregunta, qué hizo el bebé, qué salió
  bien o mal, y qué enseñó.
- **En qué archivo/formato vive:** `episodios.jsonl`, un archivo
  aparte de `sesion.jsonl`. Una línea por episodio, en JSON.
  `sesion.jsonl` es el diario completo y nunca se borra;
  `episodios.jsonl` es la lista corta de "esto sí me enseñó".
- **Cuándo se lee:** en la consolidación (sección 3), y cuando el
  bebé tiene que recordar "¿esto ya me pasó antes?".
- **Cuándo se escribe:** al terminar un turno, solo si ese turno
  enseñó algo. La decisión de "¿esto enseñó algo?" la toma el
  juicio (sección 2), y Rubén decide qué cuenta como tal
  (decisión pendiente 1, sección 6).
- **Cuándo se borra o se actualiza:** en la consolidación. Si el
  episodio ya se convirtió en regla, se borra el episodio crudo
  de `episodios.jsonl` y solo quedan 2 o 3 ejemplos difíciles.
  `sesion.jsonl` no se toca nunca.
- **Ejemplo con sumar:** "¿cuánto es 87-74?" El bebé restó bien
  y dio 13. Eso no enseña nada nuevo: no se guarda episodio.
  Pero "587965482 - 5487931875 = -4899966393" sí enseña: el bebé
  se asustó con un resultado negativo tan grande. Episodio:
  "restar un número grande de uno chico da negativo, y el
  negativo no es un error". Ese sí se guarda.

### Nivel 3 — Memoria semántica: reglas y hechos

- **Qué guarda exactamente:** reglas cortas, en palabras, que ya
  quedaron probadas. No guarda turnos, guarda lo que se aprendió
  de los turnos. Cada regla tiene: un número, la regla en una
  frase, 1 o 2 ejemplos, fecha, y cuántas veces se usó y falló.
- **En qué archivo/formato vive:** `reglas.json`, una lista de
  reglas en JSON. Mitad fuera de los pesos (estas reglas
  escritas) y mitad en los pesos (lo que qwen ya trae de fábrica,
  como que 2+2 es 4 en español).
- **Cuándo se lee:** al empezar cada sesión y en cada turno, se
  le inyectan al modelo las reglas cortas en el mensaje de
  sistema. Solo las reglas, no los episodios.
- **Cuándo se escribe:** solo en la consolidación, cuando una
  regla candidata pasa el examen con datos nuevos.
- **Cuándo se borra o se actualiza:** las reglas no se borran.
  Solo se corrigen: si una regla falla después, se marca, se
  corrige y se vuelve a examinar. Una regla mala se tacha, no se
  esconde.
- **Ejemplo con sumar:** regla 1: "para sumar, se suman las
  unidades, luego las decenas, con llevada". Regla 2: "restar un
  número mayor de uno menor da negativo, y eso no es un error".
  Con esas dos reglas, el bebé ya no necesita recordar cada
  suma que hizo.

### Nivel 4 — Memoria procedimental: lo automatizado

- **Qué guarda exactamente:** el procedimiento ya automatizado,
  lo que el bebé hace sin pensar paso por paso. No guarda
  palabras, guarda el cambio en los pesos: el LoRA.
- **En qué archivo/formato vive:** en dos lugares. (a) El
  archivo del LoRA, por ejemplo `lora_sumar/`, que es el cambio
  en los pesos. (b) `procedimientos.json`, el procedimiento
  escrito en pasos ("sumar por columnas, con llevada"), para que
  el bebé pueda explicarlo cuando se lo pidan, sin tener que
  rehacerlo cada vez.
- **Cuándo se lee:** siempre que el bebé responde. Si el
  procedimiento ya está automatizado, responde directo, sin
  llamar a la calculadora y sin repasar los pasos.
- **Cuándo se escribe:** solo en una sesión de entrenamiento,
  nunca platicando. Platicar no cambia los pesos. Entrenar sí,
  con examen y con botón de deshacer (sección 3).
- **Cuándo se borra o se actualiza:** no se borra. Se automatiza
  más. Si el entrenamiento empeora el examen, se revierte al
  LoRA anterior, que se guarda aparte como copia.
- **Ejemplo con sumar:** 2+2=4. Al principio el bebé lo calcula
  paso por paso o con la herramienta. Después de practicarlo
  muchas veces y pasarlo en examen, responde "4" directo, sin
  herramienta y sin pensar. Eso es procedimental. Y si le
  preguntas "¿cómo lo hiciste?", lo explica desde
  `procedimientos.json`, no desde los pesos.

### Nivel 5 — Memoria relacional: quién es quién

- **Qué guarda exactamente:** quién es cada persona para el bebé,
  qué le gusta, cómo hay que tratarla, y qué acuerdos hay con
  ella. No guarda sumas, guarda relación.
- **En qué archivo/formato vive:** `perfil.json`, un archivo
  JSON con una ficha por persona. Empieza con una ficha: Rubén.
  Más adelante, otra ficha para Lira, si el bebé la trata.
- **Cuándo se lee:** al empezar cada sesión, para saludar y
  tratar a cada quien como es. Y en cada turno, para decidir el
  tono.
- **Cuándo se escribe:** platicando, poco a poco. Cuando Rubén
  dice algo de él ("me gusta que me expliques despacio", "no me
  gusta que adivines"), se anota.
- **Cuándo se borra o se actualiza:** no se borra. Se actualiza:
  si un gusto cambia, se cambia el dato y se anota la fecha.
  Lo viejo no se pierde del todo, queda como "antes le gustaba".
- **Ejemplo con sumar:** en la ficha de Rubén: "le gusta que el
  bebé use la calculadora y no adivine; le gusta que le enseñen
  con ejemplos grandes; se ríe cuando el bebé se asusta con un
  negativo". Con eso, el bebé ya no le pregunta cada vez si debe
  usar la calculadora: ya lo sabe.

## 2. El juicio, arriba de todo

El juicio no es un nivel más, es la capa que decide usando todas
las memorias. Vive en un módulo aparte, `juicio.py`, con cuatro
funciones. No decide con los pesos solos: decide leyendo la
memoria de trabajo (qué pasa ahorita), la episódica (¿esto ya
pasó?), la semántica (¿qué regla aplica?) y la relacional
(¿con quién estoy hablando?).

- **Reflexión — `reflexionar(episodio)`:** piensa por qué algo
  falló. No dice solo "falló", dice "falló porque...". Trabaja
  con la episódica y la semántica. Ejemplo: el bebé se asustó
  con -4899966393. Reflexión: "no falló la cuenta, falló mi
  idea de que un resultado no puede ser negativo y grande".
- **Imaginación — `imaginar(accion)`:** simula antes de actuar.
  Genera dos o tres formas de responder, imagina qué pasaría
  con cada una, y elige. Trabaja con la semántica (reglas) y la
  de trabajo. Ejemplo: antes de responder "87-74", imagina:
  "si resto directo, da 13; si uso la herramienta, también 13;
  si adivino, puedo fallar". Elige la herramienta.
- **Inventiva — `inventar(problema)`:** combina cosas que ya
  sabe en una forma nueva. Trabaja con la semántica y la
  procedimental. Ejemplo: ya sabe sumar y ya sabe restar; para
  "¿cuánto es 87-74?" inventa: "restar es sumar al revés, puedo
  comprobar 74+13=87". No es una regla nueva copiada, es una
  combinación.
- **Criterio — `decidir(situacion)`:** decide cuándo confiar,
  cuándo verificar y cuándo preguntar. Es el que manda. Trabaja
  con todas. Ejemplo: 2+2=4, confía, responde directo. 7+5,
  confía en la herramienta, la usa. 8789547+214587, verifica con
  la herramienta aunque ya sepa sumar, porque es grande.
  Un resultado que no entiende, como el negativo enorme,
  pregunta a Rubén en vez de inventar una explicación.

Sin juicio, la memoria es solo un archivo. Con juicio, la
memoria sirve para decidir.

## 3. La consolidación, como sueño

La consolidación es el puente de lo episódico a lo semántico y
procedimental. No corre mientras platican. Corre al terminar,
como dormir. Vive en `consolidar.py`, función `consolidar()`.

Paso a paso:

1. **Cuándo corre:** al terminar el objetivo del día, o cuando
   Rubén escribe `salir` y el agente le pregunta si quiere
   consolidar, o cuando Rubén diga "a dormir". La frecuencia
   exacta es decisión pendiente 3 (sección 6).
2. **Lee los episodios:** abre `episodios.jsonl` y agrupa por
   tema: errores de suma, errores de resta, sorpresas con
   negativos, aciertos difíciles.
3. **Extrae la regla candidata:** de cada grupo, escribe una
   regla en una frase. Ejemplo: "restar un número mayor de uno
   menor da negativo, y eso no es un error".
4. **Examina con datos nuevos:** la regla se prueba con un
   examen de números que el bebé nunca vio, por ejemplo 20
   restas nuevas, fáciles y difíciles. El examen lo pone el
   programa, no el bebé, y el bebé no ve las respuestas antes.
5. **Si pasa el examen:** se guarda la regla en `reglas.json`,
   se anota el procedimiento en `procedimientos.json`, y se
   prepara el entrenamiento del LoRA para automatizarlo. Solo
   entonces se borran los episodios crudos de ese grupo en
   `episodios.jsonl`. Quedan guardados 2 o 3 ejemplos difíciles
   de ese grupo, como testigos, no todo el grupo.
   `sesion.jsonl` no se toca nunca: el diario completo queda.
6. **Si no pasa el examen:** no se borra nada. La regla queda
   como borrador, los episodios quedan pendientes para mañana,
   y se anota qué falló, para practicar eso y no otra cosa.
7. **Entrenamiento y reversión:** si se entrena el LoRA con
   esa regla, primero se guarda una copia del LoRA anterior
   (`lora_antes/`). Después del entrenamiento se hace otro
   examen ciego. Si el bebé empeora, se vuelve al LoRA anterior
   y se anota que esa regla no se automatizó todavía. Si mejora
   o queda igual, se queda el nuevo.

El olvido es por diseño: lo que ya se convirtió en regla se
olvida como episodio, y lo que no se usa se debilita. Lo que se
usa, se fortalece.

## 4. Cómo encaja la compactación en cada nivel

La compactación de dsh es una sola idea: cuando el contexto se
llena, podar resultados viejos y resumir. En nuestro bebé, esa
idea se parte en cinco, una por nivel. Por eso había que diseñar
primero la memoria: sin saber qué guarda cada nivel, la
compactación no sabría qué podar y qué cuidar.

| Nivel | Qué poda la compactación | Qué resume | Qué NO toca nunca |
|---|---|---|---|
| 1. Trabajo | Resultados viejos de herramientas y turnos viejos de esta charla, cuando ya no caben | Un resumen corto de lo que se habló, para seguir la charla | La pregunta actual y la última respuesta |
| 2. Episódica | Los episodios crudos, pero solo después de que la consolidación extrajo la regla | Nada: el episodio se convierte en regla, no en resumen | `sesion.jsonl`, el diario completo, nunca se borra ni se reescribe |
| 3. Semántica | Nada. Las reglas no se podan | Nada. Si dos reglas dicen lo mismo, se fusionan en una, con sus ejemplos | Ninguna regla se borra por vieja; solo se corrige si falla |
| 4. Procedimental | Nada en los pesos. El LoRA no se poda | El texto del procedimiento en `procedimientos.json`, si se hizo muy largo | El LoRA anterior guardado como copia, para revertir |
| 5. Relacional | Nada. Los gustos y acuerdos no se podan | Nada. Si un gusto cambió, se actualiza, no se resume | Ninguna ficha de persona se borra |

Y la regla de oro para toda la compactación: **podar el
contexto de ahorita no es borrar la memoria**. Lo que se poda
de la cabeza del momento ya está guardado en su nivel, o ya se
convirtió en regla, o ya quedó en `sesion.jsonl`. Si algo no
está guardado en ningún nivel, la compactación no lo toca.

Por eso hacerla después evita rehacerla: si la hubiéramos hecho
antes, habría podado los episodios que la consolidación
necesitaba para extraer la regla, o habría borrado el ejemplo
difícil que el examen necesitaba. Ahora cada nivel dice qué se
puede podar y qué no, y la compactación solo obedece eso.

## 5. El orden nuevo para construir

El orden original del mapa era: 1 sesión, 2 compactación,
3 memoria, 4 juicio, 5 aprendizaje, 6 herramientas. El orden
nuevo, con tu decisión, es:

1. **Sesión en archivo — HECHA.** `sesion.py` + `sesion.jsonl`.
   Ya probada por ti en tu laptop con el v2.
2. **Memoria de 5 niveles — ESTE DOCUMENTO, ahora a construir.**
   Módulo `memoria.py`, con:
   - `leer_memoria()` — lee reglas, perfil y episodios al empezar.
   - `guardar_episodio(episodio)` — añade a `episodios.jsonl`,
     solo si enseñó algo.
   - `guardar_regla(regla)` — añade a `reglas.json`, solo desde
     la consolidación.
   - `actualizar_perfil(persona, dato)` — actualiza `perfil.json`.
   - `leer_procedimiento(nombre)` — lee de `procedimientos.json`.
   Archivos: `episodios.jsonl`, `reglas.json`,
   `procedimientos.json`, `perfil.json`.
3. **Consolidación — después de la memoria.**
   Módulo `consolidar.py`, con `consolidar()` y
   `examinar(regla, ejercicios)`. Corre al terminar el objetivo.
4. **Compactación — después de la consolidación.**
   Módulo `compactar.py`, con `compactar(nivel)` — una función
   por nivel, según la tabla de la sección 4. No es una sola
   poda, son cinco podas distintas.
5. **Juicio — después de la compactación.**
   Módulo `juicio.py`, con `reflexionar()`, `imaginar()`,
   `inventar()` y `decidir()`. Usa todas las memorias.
6. **Aprendizaje / LoRA — después del juicio.**
   Entrenar el procedimiento en el LoRA, con examen ciego y
   reversión. Primero sumar por dentro, como ya decidiste.
7. **Herramientas — al final, como ya decidiste.**
   Solo cuando el bebé domine sumar por dentro, aprender a usar
   la calculadora y guardar ese uso en su memoria. La
   calculadora ya existe, pero enseñar su uso va aquí, no antes.

Un módulo por vez, probado con el agente que ya tienes, sin
tobogán. Este documento es solo el diseño: los nombres de
archivos y funciones ya están, el código se escribe pieza por
pieza cuando tú digas.

## 6. Tres decisiones pendientes para Rubén

### Decisión 1 — ¿Qué cuenta como "me enseñó algo"?

Para guardar un episodio en `episodios.jsonl`, hay que decidir
qué episodios entran y cuáles no. Si entran todos, el archivo
se llena de ruido. Si entran muy pocos, el bebé no aprende.

- **Opción A — Solo errores y sorpresas:** entra solo si el bebé
  falló, o si pasó algo que no esperaba (como el negativo enorme).
  Lo fácil y bien hecho no se guarda.
- **Opción B — Errores, sorpresas y aciertos difíciles:** entra
  lo de la A, más los aciertos que costaron trabajo (una suma
  grande bien hecha, una resta con llevada bien hecha).
- **Opción C — Lo que Rubén marque:** entra solo lo que Rubén
  diga que enseñó algo, por ejemplo escribiendo "esto guárdalo".
  El bebé propone, Rubén decide.

### Decisión 2 — ¿Cuántas repeticiones para automatizar 2+2?

Para que un resultado como 2+2=4 pase de "lo calculo" a "lo sé
directo", hay que decidir cuántas veces tiene que salir bien,
sin herramienta, antes de automatizarlo.

- **Opción A — 5 veces seguidas bien, sin herramienta.**
  Rápido, pero puede ser suerte.
- **Opción B — 10 veces bien, con examen de 20 números nuevos
  y al menos 18 bien.** Más seguro, más lento.
- **Opción C — 20 veces bien, con examen de 50 números nuevos
  y al menos 45 bien.** Lo más seguro, lo más lento.
- En los tres casos, si falla una vez en el examen, no se
  automatiza todavía y se sigue practicando.

## 7. Refinamientos de Rubén, 2026-12-05 — para pulir antes de construir

Rubén revisó este diseño y lo ve muy bien como base de inicio, con
cuatro cosas para pulir:

### 7.1 "Qué salió bien o mal, y qué enseñó" puede ser subjetivo

El episodio guarda "qué salió bien o mal" y "qué enseñó", pero eso
lo puede juzgar distinto el bebé, Rubén o el examen. Hay que
separarlo en el episodio en tres campos, no uno:
- `resultado`: lo objetivo, qué pasó (la cuenta, la herramienta, la respuesta).
- `juicio_del_bebe`: lo que el bebé cree que salió bien o mal y por qué.
- `verificacion`: lo que dice la comprobación externa — el examen, la
  herramienta, o Rubén. Esta es la que manda, no la opinión del bebé.
- `que_enseno`: solo se escribe después de la verificación, no antes.
Así el episodio no guarda una opinión como si fuera un hecho.

### 7.2 La memoria relacional también guarda la identidad del bebé

No solo la ficha de Rubén y de Lira. El bebé guarda también su
propia ficha, en `perfil.json`, como "yo":
- Quién es, cómo se llama (cuando tenga nombre), qué sabe hacer,
  qué está aprendiendo, qué le gusta, cómo le gusta que le hablen.
- Y esa identidad **cambia según aprende**: cuando domina sumar,
  cuando aprende a usar la calculadora, cuando consolida una regla,
  su ficha se actualiza, con fecha y con lo anterior guardado como
  "antes era así". No es una identidad fija, es una identidad que
  crece, como la de un niño.

### 7.3 Buscar confirmación, como los humanos

Los humanos no solo practican, buscan confirmación: preguntan
"¿está bien?", y confirman haciendo ejercicios con respuesta
conocida, como en cálculo: te enseñan el procedimiento y las
reglas, haces los ejercicios del libro y luego buscas en la
sección de resultados si lo hiciste bien.

El bebé necesita lo mismo, en tres formas:
- **Preguntar:** "¿está bien?", a Rubén, cuando el criterio lo
  decide. No es debilidad, es aprendizaje.
- **Comprobar con herramienta:** verificar una suma con la
  calculadora, una resta al revés (74+13=87), un resultado con
  otro procedimiento.
- **Ejercicios con clave de respuestas:** como el libro de
  cálculo. El examen de la consolidación es eso: ejercicios con
  respuestas conocidas, que el bebé no ve antes, y al final
  compara. Sin clave, el examen no confirma nada.

### 7.4 El sueño: confirmar, asentar, buscar en su entrenamiento y en internet, en modo off

La consolidación, el sueño, es donde el bebé confirma y asienta
su conocimiento, no solo donde borra episodios. En el sueño puede:
- Repasar las reglas con ejercicios con clave, y asentar las que
  pasan.
- Hacer una **auto-búsqueda en su entrenamiento de fábrica**:
  preguntarse a sí mismo qué ya trae de qwen sobre sumar, restar,
  procedimientos, y contrastarlo con lo que aprendió con Rubén.
  Eso no cambia los pesos, es solo consultar lo que ya sabe.
- Aplicar **investigación en internet, en modo off para el
  usuario**: mientras Rubén no está, el bebé puede buscar cómo
  se explica un procedimiento, o ejemplos, y traerlo al sueño
  para contrastarlo. Siempre en modo off, sin interrumpir a
  Rubén, y solo para aprender, no para copiar respuestas sin
  examinarlas. Lo que traiga de internet pasa por el mismo
  examen con clave antes de volverse regla.

Con estos cuatro refinamientos, el diseño queda pulido. El resto
sigue como base de inicio.

### Decisión 3 — ¿Cada cuándo corre la consolidación?

La consolidación es el sueño. Hay que decidir cuándo duerme el
bebé.

- **Opción A — Al salir, cada día:** cada vez que Rubén escribe
  `salir`, el agente pregunta si consolida, y lo hace ahí.
- **Opción B — Solo cuando Rubén diga "a dormir":** no corre
  sola nunca. Rubén manda el sueño cuando él quiera.
- **Opción C — Cada 10 episodios guardados:** cuando
  `episodios.jsonl` llega a 10 episodios nuevos, corre sola al
  terminar el turno, sin preguntar.

**DECIDIDAS 2026-12-05 por Rubén:**
- Decisión 1: por defecto A y B — solo errores/sorpresas y
  aciertos difíciles. C solo momentáneamente, como configuración,
  para enseñar algo específico que Rubén marque.
- Decisión 2: C — 20 veces bien, con examen de 50 números nuevos
  y al menos 45 bien, para automatizar 2+2.
- Decisión 3: hay que pensarla bien, porque la consolidación
  consume tokens que un usuario no querría gastar así como así.
  Debe ser una opción, configurable, y por defecto debe correr
  cuando el equipo esté en standby / inactivo, o cuando reciba
  una instrucción como "a dormir" o "a descansar" y el equipo
  quede encendido. Nunca gastar tokens sin que el usuario lo
  quiera o sin que el equipo esté en reposo.

## 8. Estado 2026-12-05: qué se cumplió y qué queda pendiente

Auditoría del 2026-12-05, comparando este diseño y las piezas
1–10 con el código actual. Lo de arriba es el diseño original;
esto es lo que pasó de verdad.

### Cumplido

- **El orden nuevo (sesión → memoria → consolidación →
  compactación → juicio → aprendizaje → herramientas) se
  construyó entero**, y luego se añadieron comunicación (8),
  aprender solo (9) y problemas en varios pasos (10), cosidas
  en `agente_bebe.py` v3.6.
- **Las 3 decisiones están decididas y en código** (ver arriba).
- **§7.1, en la práctica:** el agente y la consolidación usan
  los 4 campos del episodio, y el sueño solo promueve lo
  verificado. Pero `memoria.py` no lo exige ni lo valida.
- **§7.2, en parte:** el bebé tiene su ficha "yo" en
  `perfil.json`, creada por `herramientas.py` y leída por el
  agente. No la siembra `memoria.py`.
- **§7.3:** la confirmación con clave existe en tres sitios:
  el examen del sueño, la comprobación de lecciones de Gemini
  y la operación al revés al usar herramientas.
- **§7.4, en parte:** el sueño ya confirma pendientes
  (2026-12-05): vuelve a resolver cada episodio pendiente con
  la clave de Python y, si coincide, lo marca "confirmado:
  sueño". También es idempotente (los testigos se marcan
  `consolidado=True` y no se re-promueven).

### Pendiente, verificado en el código

- **Entrenamiento LoRA real: pendiente.** `entrenar()` nunca
  entrena, ni con todos los requisitos. No hay copia real del
  LoRA anterior (solo un marcador `PENDIENTE.txt`), ni
  restauración: `revertir_si_empeora()` solo decide. Ruta
  decidida 2026-12-05: WSL2 en la laptop de Rubén. Falta
  instalar los requisitos ahí y correr el primer entrenamiento.
- **Examen ciego de aprendizaje, con dos fallos:** es
  tautológico (Python contra sí mismo, siempre 50/50) y repite
  los datos de entrenamiento (misma semilla 7). Hay que
  corregirlo antes del primer entrenamiento real.
- **§7.4, lo que falta:** la auto-búsqueda en el entrenamiento
  de fábrica (que el bebé se pregunte qué ya trae de qwen) no
  existe en ningún módulo, y la investigación en internet en
  modo off tampoco. Lo único de internet que existe es Gemini
  como maestra, con clave y examen.
- **Juicio (§2):** `reflexionar()`, `imaginar()` e `inventar()`
  no leen ninguna memoria; solo `decidir()` lee el perfil de
  Rubén. Y `decidir()` no verifica el 20+50/45, solo un sí/no.
- **Decisión 1, modo C:** no existe como interruptor en el
  código. No hay forma de activar "solo lo que Rubén marque".
- **Borrador al fallar el examen (§3 paso 6):** no se guarda
  ningún borrador ni se anota qué falló.
- **Compactación §4, nivel 4:** el diseño pide resumir
  procedimientos largos; el código solo quita pasos repetidos
  exactos.
- **"Confirmado" por palabra:** el sueño, la compactación y el
  juicio aceptan como verificado cualquier texto que contenga
  "confirm" o "verificad". Un "sin confirmar" pasaría por
  verificado.
