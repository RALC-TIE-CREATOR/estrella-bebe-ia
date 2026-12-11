# Soberanía y decisión de liberación — Estrella

> Trabajo final del curso **Intel AI for Future Workforce — Agentic AI**,
> Unidad 5 (el entrenamiento). Estudiante: Rubén Antonio Lecona Curto.
> Preparado por Kalinda Vega, 2026-12-11. Entrega: lunes 2026-12-14.

## La afirmación, dicha con precisión

Estrella es **local-first e híbrido**:

- **Local y capaz de funcionar sin internet:** la inferencia del agente, la
  práctica a mano por el camino enrutado, la memoria de cinco niveles, los
  certificados y el estado completo del bebé. Todo eso vive y corre en la
  laptop del estudiante.
- **Externo, y declarado:** la maestra que enseña temas nuevos es la API de
  Gemini. Sin red, el bebé sigue resolviendo y practicando lo que ya sabe,
  pero no puede autoaprender un tema nuevo: si la maestra no responde, el
  autoaprendizaje se detiene por diseño, en vez de practicar a ciegas.

No se afirma «100 % privado» ni «todo es local», porque no sería verdad: la
maestra es externa. La afirmación honesta es la de arriba, y es la que se
defiende en el video.

El principio del proyecto es que el bebé no viva atrapado en un centro de
datos: es la IA de una sola persona, individualizada, un complemento y no
un esclavo. La dependencia de la maestra externa es una concesión práctica
— no hay un modelo local que enseñe con la calidad necesaria — y está
acotada: afecta solo al aprendizaje de temas nuevos, no al uso diario.

## Qué sale de la máquina y qué no

**Sale de la máquina:**

- Las peticiones a la API de Gemini durante el autoaprendizaje: el tema a
  aprender y los ejercicios/lecciones de ese tema. La llave viaja como
  credencial de la API y se carga por variable de entorno; nunca está en el
  código, en el chat ni en el repositorio.

**No sale de la máquina:**

- Las preguntas del usuario al agente y sus respuestas (inferencia local en
  Ollama).
- La práctica a mano y los exámenes ciegos (base en 4-bit y adaptadores en
  la GPU local).
- La memoria del bebé en todos sus niveles: identidad, episodios, reglas,
  procedimientos y relaciones viven en archivos JSON junto al agente.
- Los certificados, los datos de entrenamiento y los adaptadores LoRA.
- Los archivos personales del usuario: el agente no toca la música ni los
  documentos personales, y no instala ni borra nada sin aprobación humana.

**Puertos:** Ollama escucha en local (127.0.0.1). La evidencia con
`netstat -ano` y la prueba con la red restringida (Wi-Fi desactivado, misma
tarea completada) están pendientes de grabar para el video; este documento
se actualizará con esa evidencia antes de la entrega. Hasta entonces, la
afirmación de localidad se apoya en la arquitectura (inferencia y práctica
locales por diseño) y no en una captura que aún no existe.

## Conteo honesto de componentes

Componentes del sistema y dónde vive cada uno:

| Componente | ¿Local? |
|---|---|
| Modelo base Qwen3-4B / `qwen3.5:4b` | Sí |
| Modelo del agente (GGUF q8_0) | Sí |
| Adaptadores LoRA por tema | Sí |
| Runtime del agente (Python a mano) | Sí |
| Enrutador de adaptadores | Sí |
| Memoria de 5 niveles + juicio | Sí |
| Herramientas propias | Sí |
| Certificados y exámenes ciegos | Sí |
| Estado (archivos JSON) | Sí |
| Maestra Gemini (API) | **No — externa, declarada** |

Nueve de diez componentes son locales; el décimo, la maestra, es externo y
está declarado. No se dice «todo es local».

## Decisión de liberación

**Decisión: este agente NO se libera como producto.**

Razones:

1. **Dependencia externa.** El autoaprendizaje depende de la API de Gemini.
   Liberarlo como producto «local» sería una afirmación falsa mientras la
   maestra sea externa.
2. **Fallo conocido.** El modelo fusionado del agente está roto para chat
   directo (devuelve contenido vacío para casi todo en Ollama). Por
   herramientas funciona; como producto de chat, no.
3. **Guardrail sin evaluar.** Existen controles reales (lista blanca de
   herramientas, aprobación humana para entrenar/borrar/instalar, descarte
   de claves incorrectas, paro si la maestra no responde), pero falta el
   módulo de guardrail documentado con su evaluación antes/después y el
   intento de jailbreak bloqueado. Sin eso, no se libera a terceros.

**Qué impediría liberarlo en un entorno real:** exactamente lo anterior —
la dependencia de la maestra externa, el silencio del fusionado en chat
directo y la falta de un guardrail evaluado. Si algún día se liberara, las
condiciones mínimas serían: maestra local o dependencia declarada en la
afirmación, chat directo verificado, guardrail evaluado con casos antes y
después, y el paquete instalándose limpio desde el README sin modelos ni
llaves incluidos.

**Lo que sí se comparte:** el código del runtime, la documentación y los
datos de entrenamiento verificados, como trabajo final del curso, con los
modelos y las llaves fuera del repositorio (ver `.gitignore` y `SBOM.md`).
Compartir el trabajo para revisarlo no es liberar el agente como producto.

---

*Preparado por Kalinda Vega, 2026-12-11.*
