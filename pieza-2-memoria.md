# Pieza 2 del Frankenstein — Memoria en 5 niveles, el código

Para Rubén, en sencillo. Nada instalado en tu laptop, solo un archivo
para copiar cuando quieras. Esto es el diseño de
`niveles-de-memoria-diseno.md`, ya convertido en código.

## Qué es

`memoria.py` es el módulo que guarda y lee la memoria del bebé,
nivel por nivel, cada uno en su propio archivo:

- Nivel 2, episódica: `episodios.jsonl` — solo lo que enseñó algo.
  Aparte de `sesion.jsonl`, que nunca se toca.
- Nivel 3, semántica: `reglas.json` — reglas probadas. No se borran,
  solo se corrigen, y la regla anterior queda guardada.
- Nivel 4, procedimental: `procedimientos.json` — el procedimiento
  escrito en pasos, para explicarlo. El cambio en los pesos vive
  en el LoRA, no aquí.
- Nivel 5, relacional: `perfil.json` — una ficha por persona.
  Empieza con Rubén. Si un gusto cambia, el valor viejo queda
  guardado como "antes".

El nivel 1, trabajo, no vive en archivo: es la lista `mensajes`
del agente mientras corre, y se borra al salir.

## Funciones que trae

- `leer_memoria()` — lee todo al empezar: reglas, perfil,
  episodios y procedimientos.
- `guardar_episodio(episodio)` — añade a `episodios.jsonl`.
- `leer_episodios()` y `leer_reglas()` — leen esos archivos
  por separado (el doc original no las listaba, pero existen).
- `guardar_regla(regla, ejemplos)` — añade a `reglas.json`.
  Cada regla nace con contadores `usos: 0, fallos: 0`, que
  ninguna pieza incrementa todavía. Lo de "solo desde la
  consolidación" es una costumbre, no una guarda del código:
  cualquier llamador puede añadir reglas.
- `guardar_procedimiento(nombre, pasos)` — si ya existe un
  procedimiento con ese nombre, lo sobrescribe entero, sin
  guardar los pasos anteriores.
- `reglas_para_sistema()` — las reglas en texto corto, para
  inyectarlas en el mensaje de sistema del modelo.
- `corregir_regla(numero, regla_nueva)` — corrige sin borrar.
- `guardar_procedimiento(nombre, pasos)` y
  `leer_procedimiento(nombre)` — el procedimiento escrito.
- `actualizar_perfil(persona, datos)` y `leer_perfil(persona)`
  — la ficha de cada persona.

## Probado aquí, sin Ollama

Probé el módulo en una carpeta aparte, con el episodio que
enseñó algo en tu prueba: `587965482 - 5487931875 = -4899966393`,
"restar un número mayor da negativo, y no es un error".

Guardó bien: 1 episodio en `episodios.jsonl`, 1 regla en
`reglas.json` con sus ejemplos, el procedimiento de sumar en
`procedimientos.json`, y la ficha de Rubén en `perfil.json`
("le gusta que el bebé use la calculadora y no adivine").
Corregir una regla guarda la anterior, no la borra. Sintaxis
verificada. No se creó ningún archivo en tu carpeta, solo en
la carpeta de prueba, que ya se borró.

## Cómo se usa, en tu laptop

Copia `memoria.py` a tu carpeta local `Lira 2.0`, junto al
agente v2. Los archivos `episodios.jsonl`, `reglas.json`,
`procedimientos.json` y `perfil.json` se crean solos la primera
vez que se guarda algo en cada nivel.

En el agente, para usarlo, solo hace falta:
```
from memoria import leer_memoria, guardar_episodio
memoria = leer_memoria()
```

## Ajustes 2026-12-05: las 3 decisiones ya están decididas

El doc original las dejaba abiertas, pero tú ya las decidiste
el 2026-12-05, y el código las usa:

1. **Qué cuenta como "me enseñó algo": A+B por defecto** —
   solo errores/sorpresas y aciertos difíciles. C solo
   momentáneamente, como configuración, para enseñar algo
   específico que tú marques. RESUELTO 2026-12-06 (punto 2 del 4):
   el modo C ya existe como interruptor: se guarda en la tarjeta
   "yo" de perfil.json ("modo_memoria": "A+B" o "C"), con
   `leer_modo_memoria()` / `poner_modo_memoria()` en identidad.py.
   Comandos: "modo memoria C", "modo memoria A+B", "qué modo de
   memoria". En modo C nada se guarda solo, ni los errores: solo
   lo que Rubén marca con "guarda esto" en el mismo mensaje, o
   "guarda lo anterior" para el turno anterior. Verificado en vivo
   en tu laptop.
2. **Automatizar: C — 20 veces bien, con examen de 50 números
   nuevos y al menos 45 bien.** Vive en `consolidar.py`
   (`verificar_automatizacion()`), no en este módulo.
3. **Consolidación: solo en standby o cuando digas "a dormir" /
   "a descansar".** Nunca sola mientras se platica, para no
   gastar tokens sin querer.

Sobre los refinamientos del diseño §7, con honestidad:

- **§7.1 (episodio en 4 campos):** el diseño pide separar
  `resultado`, `juicio_del_bebe`, `verificacion` y `que_enseno`,
  y que `que_enseno` solo se escriba después de verificar.
  `memoria.py` no lo exige ni lo valida: `guardar_episodio()`
  acepta cualquier dict. La separación sí se usa en la práctica:
  el agente (`agente_bebe.py`) y la consolidación escriben
  episodios con los 4 campos, y el sueño solo promueve los
  que traen verificación confirmada. Pero nada en este módulo
  impide guardar un `que_enseno` sin verificar.
- **§7.2 (identidad "yo"):** el bebé sí tiene su ficha "yo"
  en `perfil.json`. No la crea este módulo: la crea
  `herramientas.py` cuando aprende una herramienta
  (`actualizar_perfil("yo", ...)`), y el agente la lee al
  empezar. `perfil.json` empieza vacío hasta la primera
  llamada; ni Rubén está sembrado de entrada.

Después de esto viene la consolidación (`consolidar.py`), y
luego la compactación, que ya sabe qué podar en cada nivel.
