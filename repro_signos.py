# Reproducción controlada de un intento de ley de los signos,
# con registro de las respuestas crudas del modelo.
# Misma función, misma librería, mismo modelo que en vivo; solo
# cambia que corre desde WSL en vez de desde el agente en
# PowerShell. Si sale bien (~85%), el problema está en el proceso
# del agente; si sale mal (~65%), el problema está en el
# bucle/lecciones.
# Log de respuestas: /tmp/repro_signos_respuestas.jsonl
# Resultado: /tmp/repro_signos.log (línea REPRO-RESULTADO)
import json
from aprender_solo import aprender_solo, _responder_con_ollama

LOG = open("/tmp/repro_signos_respuestas.jsonl", "w", encoding="utf-8")


def responder(pregunta, pista=""):
    texto = _responder_con_ollama(pregunta, "ley de los signos", pista)
    LOG.write(json.dumps({"pregunta": pregunta, "pista": bool(pista),
                          "texto": texto}, ensure_ascii=False) + "\n")
    LOG.flush()
    return texto


r = aprender_solo("ley de los signos", responder=responder)
print("REPRO-RESULTADO:", json.dumps(r, ensure_ascii=False))
LOG.close()
