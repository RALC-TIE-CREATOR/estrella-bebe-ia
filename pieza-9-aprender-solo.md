# Pieza 9: aprender solo — Rubén dice qué, el bebé lo aprende solo

Rubén pone el objetivo, por ejemplo "aprende a sumar", y el bebé
hace el resto solo, en bucle, con `aprender_solo.py`:

1. Pide una lección a Gemini (pieza 8), con 5 ejercicios y clave.
2. Practica cada ejercicio A MANO, sin calculadora: el modelo
   responde solo el número, y Python corrige con la clave.
   En problemas, responde paso a paso, un paso por línea, y
   termina con el número final solo en la última línea.
3. Cuenta cuántos lleva bien. Si falla, guarda un episodio
   con lo que le enseñó el error, y ese ejercicio queda en
   repaso: se vuelve a practicar en la siguiente lección,
   antes que los nuevos.
4. Pide otra lección, y repite hasta llegar a 20 bien
   SEGUIDOS, sin fallar en medio (la decisión 2, endurecida
   el 2026-12-06, ver abajo), o hasta 20 lecciones (antes
   eran 10, y antes 4).
5. Al llegar, se duerme solo a consolidar (pieza 3), dice
   cuántas reglas nuevas hizo, y se gana su certificado
   20/20 (ver `certificar.py`).

## Repaso con pista + no practicar sin maestra (2026-12-06)
Dos fallos vistos en "multiplicar con 2 cifras": (1) el bebé no
aprendía de sus errores: 762 episodios, solo 3 problemas, con
la misma respuesta mala 258, 252 y 252 veces. El repaso le
volvía a poner el ejercicio SIN decirle qué falló. Ahora el
repaso lleva su pista: "la vez pasada dijiste 40 y era 46, los
pasos correctos son...", y tiene que hacerlo paso a paso.
(2) Gemini no contestó ese día: 30 preguntas, 0 respuestas.
La llave se había puesto en una ventana de PowerShell que luego
se cerró. `pedir_leccion` fallaba en silencio y el bebé
practicaba 20 lecciones con la lección VIEJA guardada (problemas
del 5 de diciembre), 630 fallos. Ahora, si la maestra no contesta
y la lección guardada es de otro tema, NO practica: para y lo
dice claro. Los errores de Gemini quedan en
`errores_gemini.jsonl`. Regla para Rubén: la llave hay que
ponerla en la MISMA ventana donde corre el agente; al cerrar la
ventana, se pierde.

## La regla de la racha (2026-12-06)
Antes solo contaban los 20 bien, sin importar los fallos, y
Estrella se ganó un certificado de multiplicar por 2 cifras
con "20 bien, 164 mal", 20/184, un 11%. Eso no es dominar el
tema: estábamos siendo muy laxos. Ahora la meta es la RACHA:
20 aciertos seguidos. Un fallo la reinicia a 0. El certificado
es 20/20, mínimo 20; el total de bien y mal queda en el
informe, no en el certificado. El certificado viejo de 20/184
quedó marcado como NO VÁLIDO (con su motivo, sin borrarlo),
y `listar_certificados()` ya no lo cuenta, así que no bloquea
volver a aprender el tema. `certificar.py` tiene ahora
`invalidar_certificado(tema, motivo)`.

El bebé NO decide qué aprender: el tema lo pone Rubén.
"Aprende a sumar" es el primer objetivo.

En el agente (v3.6), comandos nuevos:

```
aprende a sumar
aprender solo restar por columnas con llevada
aprende a resolver problemas en varios pasos
```

Si el bebé ya tiene el certificado de ese tema, no vuelve a
aprenderlo desde cero: dice "¡Ya sé …! Tengo mi certificado",
con fecha. Repasar es otra cosa, y se hace con un examen.

Sin llave de Gemini, usa la lección guardada, si existe. Pero
ojo: sin llave, repite los mismos 5 ejercicios guardados en
cada lección, hasta 10 lecciones.

## Ajustes 2026-12-05

- **La corrección toma el ÚLTIMO número que dice el bebé**,
  no todos los dígitos juntos: en un problema en varios pasos,
  "40, 34, 46" no es 403446, es 46.
- **La verificación del episodio de fallo es "confirmado:
  clave: X".** Antes decía solo "clave: X", y el sueño lo
  dejaba pendiente para siempre, porque no reconocía esa
  palabra como verificación.
- **Lección vacía no cuenta.** Si la lección no trae ejercicios,
  el bebé lo dice claro y para, sin contar lecciones con 0/0.
- **El repaso solo vive en memoria** dentro de una llamada: si
  se cierra el proceso, se pierde. No se guarda en disco.
- Con honestidad, dos cosas que el doc decía y no son así:
  - "Sin Ollama, no finge que practicó: lo dice claro" — no
    es así en este módulo. Si Ollama no está o falla, el
    respondedor devuelve texto vacío, y eso se cuenta como
    un fallo más, con su episodio y su repaso. El "sin Ollama,
    lo dice claro" sí existe en el agente, no aquí.
  - El texto de `que_enseno` sin pasos dice siempre "Me
    equivoqué en esta suma, tengo que repasar la llevada",
    también para restar, multiplicar, dividir o problemas.

## Prueba

`python aprender_solo.py` corre en carpeta temporal, sin Ollama
y sin Gemini, con un respondedor falso: 3 comprobaciones
(cuenta bien y mal y el fallo queda como episodio; al llegar
a la meta se duerme, consolida y se gana su certificado; si
ya tiene el certificado, no re-aprende).
