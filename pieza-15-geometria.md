# Pieza 15: geometría de verdad — con fórmulas

Pedido por Rubén, 2026-12-06, punto 3 de su lista: la geometría
de verdad, con fórmulas, no solo multiplicaciones disfrazadas.

## El problema que arregla
El certificado viejo de "calcular áreas" era solo multiplicación
disfrazada: Gemini traía rectángulos 5x3 y el bebé no aprendía
ni el triángulo (÷2) ni el círculo. Cuando Rubén le preguntó por
el triángulo base 10 altura 6, sabía la fórmula de palabra pero
no terminaba la cuenta.

## Cómo está hecho
- La lección trae la FÓRMULA con cada ejercicio:
  `{"figura": "triángulo", "formula": "base*altura/2",
  "datos": {"base": 10, "altura": 6}, "pregunta": "...",
  "respuesta": 30}`. Rectángulo, triángulo, círculo (con pi 3.14)
  y cuadrado.
- `comunicacion._valor_formula(formula, datos)`: evalúa la fórmula
  con sus datos, solo con números, nombres de datos, + - * / ( )
  y punto decimal. Nada de texto arbitrario.
- `pedir_leccion()`: si el tema es geometría o áreas, le pide a
  Gemini ejercicios con figura, fórmula, datos y respuesta, y la
  clave se comprueba con la fórmula, no a ciegas. Un ejercicio
  con la clave mala se descarta.
- `aprender_solo`: al practicar, el bebé recibe la pista con la
  fórmula y sus datos ("Usa la fórmula base*altura/2 con..."),
  para que aprenda a aplicarla, no a adivinar el número.
- El agente: "aprende geometría" y "aprende a calcular áreas"
  van al tema "geometría: áreas de figuras".

## Pruebas (aquí, sin Gemini, con lección falsa)
- `comunicacion.py`, `aprender_solo.py` y `agente_bebe.py prueba`:
  superadas.
- Fórmulas comprobadas: triángulo 10x6/2 = 30, rectángulo 5x3 = 15,
  círculo radio 2 = 12.56, y un ejercicio con clave mala (999)
  se descarta: 3 buenos de 4.

## Para ponerlo en la laptop
Los archivos cambiados (`comunicacion.py`, `aprender_solo.py`,
`agente_bebe.py`) están en el workspace de Kalinda. Cuando el
SSH vuelva (WSL se durmió: hay que correr `sudo tailscale up` y
`sudo service ssh restart` en Ubuntu), Kalinda los copia y los
prueba en vivo. O Rubén los copia a mano a la carpeta Lira 2.0.
Después: `aprende geometría` en el agente, con la llave de
Gemini puesta en la misma ventana.
