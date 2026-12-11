# Pieza 6 del Frankenstein — Aprendizaje / LoRA, el entrenador de dentro

Para Rubén, en sencillo. Nada instalado en tu laptop, solo un archivo
para copiar cuando quieras. Esto es el diseño de
`niveles-de-memoria-diseno.md`, secciones 2, 3 y 5, y de
`memoria-y-pesos.md`: los pesos solo cambian en una sesión de
entrenamiento, nunca platicando.

## Qué es

`aprendizaje.py` es el entrenador de dentro: el bebé genera sus
propios ejercicios, prepara sus datos, se examina a ciegas, y
solo guarda el cambio si el examen mejora o queda igual.

## Honestidad primero: qué hace y qué NO hace

**Sí hace:**
- Genera ejercicios nuevos con clave, que el bebé nunca vio.
- Prepara el archivo de datos para entrenar, con la pregunta,
  el procedimiento en pasos y la respuesta.
- Revisa qué falta para entrenar de verdad, sin instalar nada.
- Guarda la copia del LoRA anterior, para revertir.
- Corre el examen ciego del procedimiento: 50 ejercicios
  nuevos, mínimo 45 bien.

**No hace:**
- No entrena los pesos de qwen de verdad, ni finge que lo hizo.
  Entrenar un LoRA de 4B necesita torch + peft (o Unsloth) y
  una GPU con memoria suficiente, y eso no está en este espacio
  ni se instala solo. Si falta algo, `entrenar()` lo dice claro
  y no crea ningún peso falso.
- Y más fuerte todavía, verificado en el código: aunque TODOS
  los requisitos estén presentes, `entrenar()` tampoco entrena.
  Solo devuelve "listo para entrenar, corre el entrenamiento
  aparte". En todo el archivo no hay ninguna carga de modelo,
  ni entrenador, ni bucle de entrenamiento. El entrenamiento
  real no tiene ninguna ruta de ejecución en este código.
- El examen que corre aquí comprueba el procedimiento, no los
  pesos del modelo. El examen ciego con el modelo de verdad es
  un paso aparte, después del entrenamiento real, con los mismos
  50 ejercicios y el mismo mínimo.
- Tampoco guarda la copia del LoRA anterior: `preparar_entrenamiento()`
  solo crea la carpeta `lora_antes/` y un marcador `PENDIENTE.txt`.
  Si hubiera un LoRA anterior de verdad, no se respaldaría.
  Y `revertir_si_empeora()` solo decide ("revertir" o "quedarse
  con el nuevo"): no mueve, copia ni restaura ningún archivo,
  ni anota que esa regla no se automatizó todavía, como pedía
  el diseño §3 paso 7.

## La ruta de entrenamiento: decidida 2026-12-05

Tú decidiste el 2026-12-05: **WSL2 en tu laptop**. La ruta de
Colab queda descartada. Falta el paso siguiente: instalar y
comprobar los requisitos en WSL2 (torch, peft, transformers,
trl, unsloth) y correr ahí el primer entrenamiento de verdad,
con los datos y el examen que esta pieza ya prepara. Hasta
entonces, `automatizado` sigue en False y ningún peso ha
cambiado en ningún lado.

## Ajustes 2026-12-05: dos fallos honestos del examen

Revisando el código con lupa, el examen ciego tenía dos
problemas que el doc no decía. RESUELTOS 2026-12-06 (punto 5
del 4):

1. **El examen era tautológico.** Calculaba `a + b` en Python y
   lo comparaba con el `esperado`, que se calculó con la misma
   operación. Daba 50/50 siempre. Ahora cada ejercicio se le
   pregunta al modelo (Ollama, think=False, temperature 0, solo
   el número) y se califica con la clave de Python. Sin Ollama,
   dice que no hay examen y no inventa un 50/50.
2. **El examen repetía los datos de entrenamiento.** Los dos
   usaban la semilla fija 7: los 50 ejercicios del examen eran
   idénticos a los 50 primeros datos. Ahora el entrenamiento usa
   la semilla 7 y el examen la 12345, y el examen excluye los
   números del archivo de entrenamiento. Verificado en vivo con
   el modelo real: 10/10 con números nuevos de la semilla 12345.
   Además, `generar_ejercicios()` es
   determinista: cada llamada con el mismo tema da los mismos
   ejercicios.

El examen de promoción de reglas (20 ejercicios, mínimo 18)
no vive aquí: vive en `consolidar.py`. Y `generar_datos_entrenamiento()`
prepara 100 ejercicios por defecto (la auto-prueba usa 20).

## El orden, como ya decidiste

Primero aprender a sumar por dentro, con el procedimiento, y
solo cuando lo domine (20 veces bien + examen de 50 con al
menos 45 bien), enseñarle a usar la calculadora y guardar ese
uso en su memoria. La calculadora ya existe, pero enseñar su
uso va después, no antes.

## Funciones que trae

- `generar_ejercicios(tema, n)` — ejercicios nuevos con clave.
- `generar_datos_entrenamiento(tema, n)` — prepara el archivo
  de datos, sin entrenar.
- `verificar_requisitos()` — revisa qué falta, sin instalar nada.
- `preparar_entrenamiento(tema)` — deja la copia anterior, la
  configuración del LoRA y los datos.
- `examen_ciego(tema)` — 50 ejercicios nuevos, mínimo 45 bien.
- `entrenar(tema)` — con guarda: si faltan requisitos, se niega.
- `revertir_si_empeora(antes, despues)` — si el examen empeora,
  se vuelve al LoRA anterior.

La configuración del LoRA es chica a propósito: r=8, alpha=16.
Un LoRA chico cambia poco los pesos, y eso es lo que se quiere
para un bebé que aprende una cosa a la vez. No es una
configuración medida, es un punto de partida para probar en la
ruta que elijas, y se anota como tal.

## Cómo se usa, en tu laptop

Copia `aprendizaje.py` a tu carpeta local `Lira 2.0`, junto a
las piezas anteriores y el agente v2.

O corre el archivo directamente para ver su auto-prueba:

```
python aprendizaje.py
```

## Probado aquí, sin Ollama, sin GPU

La auto-prueba corre en una carpeta temporal, con el episodio
del negativo grande:
- 50 ejercicios nuevos, con clave, sin repetir lo visto.
- Datos preparados (20), sin entrenar nada.
- Requisitos revisados, sin instalar nada: aquí faltan torch,
  peft, transformers, trl y unsloth.
- Preparar deja la copia anterior, la configuración y los datos.
- Examen ciego 50/50 (mínimo 45).
- `entrenar()` se niega sin requisitos y no crea pesos falsos.
- Revertir decide bien, según el examen.
- `sesion.jsonl` quedó intacta, mismo hash antes y después.

## Lo que sigue

Después de esto viene la última pieza del orden, las herramientas
(pieza 7): enseñarle a usar la calculadora y guardar ese uso en
su memoria, solo cuando ya domine sumar por dentro. Y queda
pendiente el entrenamiento real en WSL2: instalar los requisitos
ahí y correr el primer LoRA de verdad, corrigiendo antes los dos
fallos del examen de arriba (que el examen no repita los datos
de entrenamiento, y que compruebe el procedimiento de verdad).
