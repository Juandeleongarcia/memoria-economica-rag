# Fase 10 — candidato generativo/extractivo

Base c51813f. Conservados SQLite, FAISS, E5 Small, Qwen3.5:4b y fuentes.
No se descargan documentos ni modelos, no se recalculan embeddings y no se modifica frontend ni cálculos.

## Diagnóstico reutilizado
La fase 9 demuestra cinco fallos distintos: pasajes que no llegan al contexto (políticas),
pasajes ignorados (reforma agraria japonesa), hechos generados incorrectos (receptor del préstamo),
falsos rechazos (años 20/1920s, signo monetario) y atribuciones a otra evidencia.
Se conservan los validadores existentes; sus rechazos no se toman como una prueba completa de veracidad.
No se añaden validadores semánticos ni otra generación para juzgar la primera.

## Candidato y protocolo
A ejecuta el motor estable y su cliente JSON original. B usa el mismo Qwen local con
prompt natural y recuperación complementaria por facetas genéricas, además del corpus principal.
Cada faceta tiene turno antes de completar el contexto; se permiten pasajes del mismo documento
respetando límites. No garantiza cubrir todos los países/episodios: sigue siendo una limitación.
C reutiliza cada B, sin segunda llamada. Una paráfrasis no se considera respaldada por tener
una etiqueta válida. Solo una oración completa literal puede superar la comprobación suficiente
conservadora; se muestran por separado extractos originales y explicación conservada.
Esto rechaza también traducciones correctas no verificables automáticamente: límite deliberado.

El respaldo busca además unidades canónicas en los documentos explicativos por conceptos
bilingües raros, mecanismos generales, diversidad y fechas explícitas. Nunca incorpora golds,
respuestas preparadas ni selecciones manuales. Las citas se revalidan contra texto canónico y
permisos antes de mostrarse. Las ventanas no equivalen siempre a párrafos completos; se mantienen
referencias y offsets, sin editar causas o condiciones. Los extractos conservan su idioma original.
C avisa de cobertura parcial y no se califica como completo por su mera literalidad.

Se fijan seis preguntas pareadas A/B (cuatro desarrollo y dos adicionales), máximo doce llamadas.
Las dos consultas cuantitativas de fase 9 se reutilizan exclusivamente como regresión del código
numérico intacto, sin inflar la exactitud histórica. La mixta se ejecuta en ambas condiciones.
La configuración de generación/recuperación se congela antes de las preguntas nuevas.
El filtro extractivo se revisa durante desarrollo y se aplica offline: no cambia los resultados B.
La última ampliación extractiva ocurrió tras conocer la abstención A de N1 y antes de N2;
por tanto N2 es la comprobación nueva estricta de esa versión final de C. N1 no se presenta
como evaluación independiente del postprocesador final. Los checkpoints originales se conservan.

## Límites y decisión
No se declara alcanzado el 80%. Los extractos reducen el riesgo de invención en los casos
pertinentes, pero pueden omitir una faceta o seguir siendo poco pertinentes. El filtro por
conceptos no certifica el contexto histórico: la comparación China/Rusia exige distinguir etapas.
No se promueve el candidato automáticamente. La aplicación mantiene el motor estable.
La prueba no demuestra todavía una mejora general ante preguntas desconocidas.

Las respuestas A/B y C finales, exactamente como texto de usuario, están en
respuestas_completas.md; los tiempos y memoria en resultados.json. C incluye datos deterministas
intactos cuando la pregunta es mixta. El tiempo C suma el A/B medido y el postprocesado;
no se inventa una ejecución independiente más rápida. RSS corresponde al proceso Python,
no al total de Ollama ni al ordenador. Cachés compartidas y una observación por configuración:
no es una comparación estadística de velocidad.

## Reproducibilidad
Resultados y reservas están en outputs/fase10; doce llamadas como máximo y sin reintentos de
IDs reservados. No usar las 60 reservadas. Para rehacer el informe sin inferencias:
`.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase10.py`.
La primera congelación reproduce el generador y recuperador de checkpoint 68a63ca;
las revisiones de C son posprocesamiento documentado, sin repetir llamadas.
El prototipo se invoca desde scripts/evaluar_fase10.py y no está conectado a la fábrica web.
Es candidato experimental funcional, no una configuración productiva activada.

## Revisión final de respuestas completas

Revisión asistida, sin adjudicación independiente. El estado interno del motor no es la calificación.

| Caso | A | B | C | A s | B s |
|---|---|---|---|---:|---:|
| D1 | abstencion_injustificada | incorrecta | parcial | 24.03 | 56.24 |
| D2 | parcial | parcial | parcial | 90.37 | 58.94 |
| D3 | abstencion_injustificada | parcial | parcial | 23.93 | 46.04 |
| D4 | parcial | parcial | parcial | 27.22 | 41.02 |
| N1 | abstencion_injustificada | incorrecta | incorrecta | 23.67 | 57.28 |
| N2 | abstencion_injustificada | parcial | abstencion_injustificada | 22.90 | 55.32 |

A: cuatro abstenciones injustificadas y dos parciales. B: cuatro parciales y dos incorrectas. C: cuatro parciales, una incorrecta y una abstención injustificada. Ninguna completamente correcta; no se alcanza el 80%.

D1 C recupera automáticamente circuito de préstamos/reparaciones y planes, pero repite mecanismos y omite parte de las tensiones. D2 C recupera causas y política fiscal contractiva, sin completar las medidas de combate. D3 sigue sin comparar suficientemente Alemania. D4 conserva cifras exactas y pasajes de recuperación, pero no desarrolla todo el impacto inicial. N1 mezcla etapas y un pasaje coyuntural de 1999, insuficiente para comparar liberalizaciones. N2 es un falso negativo del filtro extractivo pese a una síntesis B parcialmente respaldada.

La selección compuesta no se ha resuelto. El respaldo es útil en parte del desarrollo, pero no demuestra generalización en la comprobación nueva estricta N2. Se mantiene experimental. Las explicaciones generadas se muestran como B para evaluación; no se publican como verificadas en C.

La última corrección permite cuatro facetas para no eliminar un segundo año cuando también se piden causas y políticas. No afecta las seis consultas ejecutadas (ninguna requería más de tres). Se prueba como contrato, sin repetir generaciones.

267 pruebas Python superadas en la batería y dos contratos de fase 10 comprobados tras las revisiones finales; diez frontend. Las pruebas no certifican calidad histórica. Se conservan cuatro eliminaciones antiguas fuera de los commits.
