# Pieza 7 del Frankenstein — Herramientas, enseñarle a usar la calculadora

Para Rubén, en sencillo. Nada instalado en tu laptop, solo un archivo
para copiar cuando quieras. Es la última pieza del orden nuevo en
`niveles-de-memoria-diseno.md`, sección 5, paso 7.

## Qué es

`herramientas.py` enseña al bebé a usar la calculadora, y guarda
ese aprendizaje en su memoria, como una cosa que él sabe hacer.

## La diferencia que importa: tu crítica

La calculadora ya existía desde el primer agente, pero eso no era
enseñarle a usarla: la herramienta se creó PARA el bebé, no se le
ENSEÑÓ al bebé. Cambiar el mensaje de sistema a "usa siempre la
herramienta" tampoco sería aprender: sería obedecer una orden
escrita fuera de él.

Aprender a usar una herramienta es otra cosa: saber qué es, para
qué sirve, cuándo usarla, cuándo NO usarla, cómo llamarla, cómo
comprobar el resultado, y guardar todo eso en su memoria para la
próxima vez, sin que nadie se lo tenga que volver a decir.

## El orden, como ya decidiste

Primero aprender a sumar por dentro, con el procedimiento, y SOLO
cuando lo domine (20 veces bien + examen de 50 con al menos 45
bien), enseñarle a usar la calculadora. Como en la escuela:
primero a mano, después la calculadora.

Si no domina sumar todavía, esta pieza se niega a enseñarle la
herramienta, y lo dice claro. Eso no es un error, es el orden
que tú pusiste.

## Qué guarda el aprendizaje

- `herramientas.json`: una ficha por herramienta, con qué es,
  para qué sirve, cuándo usarla, cuándo no, cómo se llama,
  fecha en que la aprendió, y cuántas veces la usó bien. También
  guarda `aprendida_despues_de_dominar: True`.
- Ojo: este módulo solo conoce dos herramientas, `sumar` y
  `restar`. No hay una herramienta "calculadora" genérica, ni
  multiplicar ni dividir aquí. Esas dos últimas viven en el
  agente (`agente_bebe.py`, v3.5), no en esta pieza.
- `procedimientos.json`: el procedimiento escrito de cómo
  usarla, para que el bebé pueda explicarlo cuando se lo pidan.
- `perfil.json`, ficha "yo": cuando aprende una herramienta, su
  propia identidad se actualiza: "ya sé usar la calculadora",
  con fecha, y lo anterior queda guardado.

## Cómo se comprueba el resultado

Como en cálculo, con la operación al revés: si la calculadora
dice que 87-74=13, se comprueba con 74+13=87. Si la comprobación
no da, el uso se anota como fallido, no como aprendido. Sin
comprobación, el uso no confirma nada. Matiz: el resultado
devuelve `usada: True` aunque la comprobación falle; solo el
campo `comprobacion_ok: False` marca el fallo, y los contadores
(`veces_usada` sube, `veces_bien` no).

## Ajustes 2026-12-05

- **La puerta es siempre dominar sumar, también para restar.**
  La ficha de `restar` dice "cuando el bebé ya domina restar
  por dentro", pero la guarda real solo comprueba el dominio
  de suma (20 veces + examen de 50 con al menos 45). Esa
  condición de la ficha nunca se comprueba.
- **La guarda exige el total exacto.** Un examen con 45/49 o
  47/51, aunque supere el mínimo de 45, daría "no listo",
  porque el total tiene que ser exactamente 50.
- **La práctica usa 5 ejercicios fijos**, siempre los mismos:
  (7,5) sumar, (87,74) restar, (20,15) restar, (8789,2547)
  sumar, (100,250) restar. Su texto dice que excluye números
  ya vistos, pero el código no lee `episodios.jsonl` nunca.
  Y si una herramienta no está aprendida, la práctica no
  avisa: esos usos simplemente no suman a "bien".
- **La ficha "yo" solo guarda la última herramienta.** `sabe_usar`
  es un solo campo: tras aprender `sumar` y luego `restar`,
  vale "restar", y "sumar" solo sobrevive en `ficha["antes"]`.
  La identidad no acumula la lista de herramientas que sabe usar.
- **El procedimiento guardado tiene 4 pasos fijos** ("decide con
  el criterio…", "llama a sumar(a, b).", "comprueba con la
  operación al revés.", "si da, responde…"), bajo la clave
  `usar_sumar` / `usar_restar`.

## Funciones que trae

- `verificar_si_listo_para_herramienta(veces_bien, examen)` —
  ¿ya domina sumar por dentro?
- `ensenar_herramienta(nombre, veces_bien, examen)` — enseña
  y guarda el aprendizaje, o se niega si no domina todavía.
- `usar_herramienta(nombre, a, b)` — usa una herramienta ya
  aprendida, y comprueba el resultado al revés.
- `practicar_uso_herramienta()` — 5 ejercicios con clave, para
  practicar el uso.

## Cómo se usa, en tu laptop

Copia `herramientas.py` a tu carpeta local `Lira 2.0`, junto a
las piezas anteriores y el agente v2.

O corre el archivo directamente para ver su auto-prueba:

```
python herramientas.py
```

## Probado aquí, sin Ollama

La auto-prueba corre en una carpeta temporal:
- Sin dominar sumar, no se enseña la herramienta.
- Dominando (20 veces + examen 47/50), sí se enseña y se
  guarda en los tres archivos.
- Usar una herramienta no aprendida, se niega.
- Usar la aprendida da 12, comprobado con 12-5=7.
- Restar 100-250 da -150, comprobado.
- La ficha cuenta cuántas veces la usó y bien.
- Práctica con clave 5/5.
- `sesion.jsonl` quedó intacta, mismo hash antes y después.

## El Frankenstein, completo

Con esta pieza, las 7 piezas del orden nuevo están construidas
y probadas aquí, y ya cosidas en un solo agente (`agente_bebe.py`,
v3.6, con 9 piezas contando comunicación y aprender solo).

Queda pendiente el entrenamiento real: ruta decidida, WSL2 en
tu laptop (2026-12-05). Falta instalar los requisitos ahí y
correr el primer LoRA de verdad.
