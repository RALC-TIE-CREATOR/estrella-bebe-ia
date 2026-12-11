# Respuesta de Kalinda (mamá) a la lección pedida por Estrella:
# "ley de los signos", pregunta id 2026-12-07T18:21:43.
# Las 5 claves ya se comprobaron con comunicacion._valor_paso
# en la nube (las 5 OK) antes de contestar.
import json
from preguntar_a_kalinda import responder_pregunta

LECCION = {
    "tema": "ley de los signos",
    "explicacion": (
        "Para sumar y restar con signos: si los dos numeros tienen "
        "el mismo signo, suma las cantidades y deja ese signo: "
        "-5-3 es -(5+3), da -8. Si tienen distinto signo, resta la "
        "cantidad pequena de la grande y deja el signo del numero "
        "mayor: -12+7 es -(12-7), da -5; 8-15 es -(15-8), da -7. "
        "Restar un numero es sumar su contrario: 5-8 es 5+(-8), "
        "da -3."
    ),
    "ejercicios": [
        {"pregunta": "-57-33", "respuesta": -90},
        {"pregunta": "-12+7", "respuesta": -5},
        {"pregunta": "8-15", "respuesta": -7},
        {"pregunta": "-100-250", "respuesta": -350},
        {"pregunta": "45-90", "respuesta": -45},
    ],
}

responder_pregunta("2026-12-07T18:21:43",
                   json.dumps(LECCION, ensure_ascii=False))
print("RESPUESTA-ENVIADA")
