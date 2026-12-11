# Enrutado por el runtime — diseño (Pieza 18)

Fecha: 2026-12-10. Decisión de Rubén (opción A): un adaptador por tema,
elegido por el runtime, sin fusionar. El LoRA conjunto tocó techo
(resta 30→42→44→32) y se cerró; no hay v5.

## La idea en una frase

El LoRA es solo el cuaderno de procedimientos; la escuela es el runtime.
Hasta ahora la práctica a mano abría siempre el mismo cuaderno (el modelo
fusionado por Ollama). Ahora el runtime abre el cuaderno del tema que se
practica: `lora_suma`, `lora_resta`, `lora_signos` o `lora_multiplicar`,
cada uno medido por separado en examen ciego (50/50, 49/50, 49/50, 47/50).

## Mapa de adaptadores (registro)

Vive en `adaptadores.json`, en esta misma carpeta. Cada tema registra:
carpeta del adaptador, examen ciego (aciertos/50, fecha, mínimo 45) y
si está aceptado. El enrutador solo usa adaptadores aceptados; si un
tema no tiene adaptador aceptado, NO practica: lo dice claro y se para,
como manda la regla de no practicar a ciegas.

| Tema | Adaptador | Examen ciego | Aceptado |
|---|---|---|---|
| suma | lora_suma | 50/50 (2026-12-06) | sí |
| resta | lora_resta | 49/50 (2026-12-07) | sí |
| signos | lora_signos | 49/50 (2026-12-08) | sí |
| multiplicar | lora_multiplicar | 47/50 (2026-12-09) | sí |

## Clasificador de tema

El tema lo pone quien pide la práctica (Rubén, o el ciclo de
autoaprendizaje), no el modelo. El enrutador normaliza ese texto a una
de las cuatro claves, por palabras completas (no por subcadena:
"dividir con resto" NO es resta):

- contiene "signo(s)" → `signos` (el tema exterior manda: un ejercicio
  de signos contiene una resta dentro, pero se practica como signos)
- contiene "multiplic..." → `multiplicar`
- contiene "resta" o "restar" → `resta`
- contiene "suma" o "sumar" → `suma`
- nada de lo anterior → tema desconocido → error, no se practica

## Carga: una base, cuatro adaptadores, nunca dos a la vez

- La base (`modelo_base_Qwen3-4B`) se carga UNA vez en 4-bit por
  transformers, en la GPU, como en `evaluar_conjunto.py`. Cargar la
  base tarda ~3 minutos (disco C: en OneDrive); es el costo fijo de
  abrir la escuela.
- Los cuatro adaptadores se cargan sobre esa base con
  `PeftModel.load_adapter(carpeta, adapter_name=tema)` y se activan
  con `set_adapter(tema)`. El primer adaptador entra con
  `PeftModel.from_pretrained`; cambiar de adaptador ya cargado tarda
  ~1,5 s.
- Nunca se fusionan: no hay `merge_and_unload`, no hay GGUF nuevo,
  no hay `ollama create`. La fusión es lo que rompió el chat directo.
- El registro de qué adaptador está activo vive en el enrutador
  (`activo`, `cargados`, `tiempos`) y en el resultado de cada
  práctica (`responder: enrutado:<tema>`, `modelo_practica`).

## El respondedor enrutado

`enrutador.responder(tema, pregunta, pista="")`:

1. Clasifica el tema. Sin adaptador aceptado → error explícito.
2. Activa el adaptador del tema (si no es el activo, cambia).
3. Construye el prompt EXACTO con el que se midió el adaptador
   dedicado (`entrenar_lora.py`, `_responder_con_lora`):
   `Responde solo con el número, sin palabras.\n{pregunta}`
   Sin ChatML, sin system largo. El adaptador genera sus pasos y
   cierra con `Respuesta: N`; el que califica toma el ÚLTIMO
   número, como siempre.
4. Genera codicioso (`do_sample=False`), hasta 256 tokens nuevos.
5. Si hay pista (repaso de un fallo), se antepone como texto:
   `{pista}\nAhora hazlo tú: Responde solo con el número, sin
   palabras.\n{pregunta}`. Es el mismo trato que le da el camino
   de Ollama; en el examen no hay pista, así que la medición no
   cambia.

## Dónde corre y dónde NO corre

El enrutador solo vive en el venv de entrenamiento de WSL
(`.venv-entrenar`: torch, peft, GPU). El agente corre en el Python
3.11 de Windows, sin torch: por eso la práctica enrutada es
OPTATIVA (`usar_enrutador=True`) y el camino por defecto sigue
siendo Ollama. El agente (`agente_bebe.py`) NO se cambió: sigue con
el modelo fusionado por herramientas, que funciona.

- `aprender_solo(tema, meta, responder=None, usar_enrutador=False)`:
  con el flag, el respondedor por defecto es el enrutado; sin
  adaptador para el tema, devuelve `{"error": ...}` y se para.
- `practicar(tema, meta, responder=None, modelo=..., usar_enrutador=False)`
  en `aprender_nuevo.py`: igual. El certificado sigue exigiendo
  meta 20; el adaptador dedicado ES el bebé (su propio cuaderno),
  así que la práctica enrutada certifica igual que por Ollama y se
  registra como `modelo_practica: enrutado:<tema>`. El ciclo
  `aprender_nuevo()` pasa el flag y anota en `sabe_hacer` con la
  misma regla.

## Qué pasa si algo falla

- Tema sin adaptador (dividir con resto, geometría, problemas en
  varios pasos): error `sin_adaptador`, la práctica se para. NO hay
  caída silenciosa al modelo fusionado ni a la base: practicar con
  el cerebro equivocado corrompería el certificado.
- El adaptador no carga (carpeta rota, falta el archivo): error
  `adaptador_roto`, se para, se registra cuál.
- El modelo contesta vacío (silencio): se cuenta como fallo, como
  hoy con Ollama. La verificación mide la tasa de silencio por
  tema; si el enrutado calla como el fusionado, se reporta, no se
  esconde.
- Sin GPU / sin el venv de entrenamiento: error claro, no se finge.

## Debilidad conocida del formato viejo (reportada, no arreglada)

El adaptador de suma es anterior al parche EOS y en el camino crudo
cicla: escribe los pasos, cierra con `Respuesta: N` y lo repite hasta
agotar los 256 tokens (~48 s por ejercicio, frente a ~10 s de la
resta, que contesta solo el número y se calla). El examen toma el
último número, así que la nota no depende del ciclo, pero la
práctica de suma por el enrutador es lenta. Arreglarlo sería
reentrenar `lora_suma` con el parche EOS; eso es decisión de Rubén,
no de este parche.

## Verificación

`verificar_enrutado.py` (en esta carpeta): examen ciego de 50 por
tema por el camino enrutado (mínimo 45) con una sola instancia del
Enrutador, más práctica a mano real de 5 ejercicios frescos por tema
con los pasos crudos y la tasa de silencio. Resultados en
`verificacion_enrutado.json` y `verificacion_enrutado.log`.

## Lo que este diseño NO promete

- No arregla el silencio del modelo fusionado en chat directo; solo
  no lo empeora, porque no fusiona.
- No entrena nada nuevo: los adaptadores dedicados se usan tal cual,
  con su formato viejo.
- No sirve para temas sin adaptador: esos siguen por Ollama o no se
  practican, según el tema.
