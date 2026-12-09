# Evaluación intensiva — punto de control, fase en curso

## Cierre del bloque del 09/12/2026 — parcial, detenido por cuota

**128 resultados terminales de 280**: 49 nuevos, 79 anteriores íntegros por SHA.
127 respuestas/decisiones de ámbito o evidencia y un error técnico (Q0029, HTTP400
json_validate_failed). **152 sin resultado**: 40 con referencia preparada, 50
documentales/mixtas aún sin referencia suficiente, dos premisas pendientes y los
60 finales reservados. No confundir resultado técnico guardado con acierto.

Groq devolvió HTTP429 **TPD** en Q0107 el 09/12/2026 a las 16:31:54 UTC
(17:31:54 Madrid). `continuacion.json` registra esa solicitud y retry-after57s.
Se detuvo el lote, no se reintentó para aprovechar la reposición gradual. No queda
ejecutor de evaluación activo al cierre; la aplicación personal se conserva.

Uso conocido hoy: 75 llamadas con usage, 169.453 tokens (incluye etapas de Q0107
incompleta). Acumulado de los dos bloques: 165 llamadas/370.586 tokens; no es uso
total de la cuenta ni consumo de errores sin usage. Casi todas las esperas del
registro no tienen un 429 remoto asociado; revisar presupuesto local. La suma de
esperas guardadas en los 49 resultados nuevos es 1.757,5s, sin incluir todas las
interrupciones pendientes. No se promete latencia de demostración aislada.

Calidad provisional: 80 correctas, siete parciales, siete incorrectas, dos
abstenciones justificadas, nueve injustificadas, un fallo técnico y 22 sin evaluar.
Son 64 contratos numéricos, 41 revisiones asistidas y un error técnico clasificado;
revisión humana independiente completada: cero. No equivalen a accuracy de todo
el banco ni a los estados `suficiente/parcial` que declara el motor.

168 referencias de desarrollo preparadas. Recuperación local: 38 preguntas,
114 búsquedas, sin Groq; experimento bilingüe aparte de 16 parejas, no activado.
Regresiones completas: 161 Python y 10 JavaScript correctas. Sin descargas,
reconstrucciones, cambios de permisos/motor/UI ni ejecuciones finales.

### Continuación segura

1. Comprobar procesos y cuota suficiente; no iniciar un segundo lote simultáneo.
2. Leer `baseline_v1/continuacion.json` y los cuatro JSON de métricas/calidad/coste/
   matriz en `docs/evaluacion/`. Las listas de IDs pendientes completas están allí.
3. Ejecutar el mismo comando `scripts/evaluar_rag.py --ejecutar` cuando proceda.
   Omite todos los terminales, incluido Q0029. También recoge referencias preparadas
   después de pasar por sus IDs: el orden puede comenzar por estas antes de Q0107.
   No equivale a repetir preguntas ya terminadas. No ejecutar la partición final.
4. Q0107 conserva UUID/conversación e intentos. Tras cerrar el proceso, la caché
   de etapas en memoria se pierde: puede necesitar repetir etapas incompletas,
   con nuevo consumo; no se repiten resultados terminales. Conservar su trazabilidad.
5. Completar las 52 referencias aún insuficientes desde fuentes originales locales,
   sin convertir coincidencias de título en permisos o gold. Las tres ausencias
   WDI son acotadas a una fuente, no ausencia global.
6. Usar otra revisión para corregir y comparar el motor; no mezclar con baseline.
   Antes de una reanudación tras más de siete días, revisar retención de la DB de
   conversaciones: no recrear silenciosamente contexto perdido.

Informe de bloque: `docs/evaluacion/informe.md`. Datos y respuestas completas están
solo en `outputs/evaluacion_intensiva/`, fuera de Git. La fase sigue pendiente.

## Reanudación del 09/12/2026

Checkpoint intermedio: 110 resultados (31 nuevos), originales 79 sin cambios y
ninguna referencia usada alterada. 161 regresiones Python y 10 frontend correctas.
Motor productivo intacto. Ejecutándose el lote de desarrollo, log
`.cache/evaluacion_reanudada_20261209.log`. Los agregados actuales pueden ser más
recientes que esta nota: leer `docs/evaluacion/metricas_baseline.json`,
`calidad_provisional.json`, `coste.json` y `matriz_cobertura.json`.
Hay 164 referencias de desarrollo preparadas: se añadieron seis controles,
tres ausencias acotadas contrastadas con CSV y dos referencias de reconstrucción.
54 referencias documentales/mixtas y dos premisas siguen pendientes. Los 60 finales
siguen reservados. La comparación local creció de 32 a 34 preguntas (102 búsquedas);
no se modificó el sistema para favorecerlas. La nota de calidad es provisional:
contratos numéricos estrictos y revisiones asistidas expresas, sin revisión humana.

Estado recuperado: 79 resultados terminales de desarrollo, 201 pendientes. Se han
guardado sus SHA-256 privados en `baseline_v1/conservacion_79.json` y se ha
comprobado que el motor/configuración siguen coincidiendo con la huella congelada.
No queda ningún ejecutor de evaluación activo; los dos procesos de la aplicación
personal se conservan. El corte anterior fue HTTP 429 TPD en Q0029, 08/12 a las
19:57:15 UTC. Reanudar solo IDs sin resultado; 60 finales siguen reservados.

El bloque anterior terminó con 156 pruebas Python (12,380 s) y 10 JavaScript
correctas. Sus informes pendientes se han recuperado sin repetir consultas. La
sincronización de este punto de control precede al siguiente lote real autorizado.

08/12/2026. Partida: `4af053b`. Diseño, motor, único LLM y permisos productivos
sin modificar. La fase NO está terminada y no debe presentarse como evaluación
completa. Leer este archivo y los resultados privados antes de reanudar.

## Preparado y verificado

- Releídos PDF oficial (4 páginas), metodología completa, código, README,
  dependencias y datos del ZIP. Sus cifras son simuladas y no son referencia real.
- SQLite: integrity_check correcto (848,573 s), foreign_key_check sin errores
  (166,894 s), sin ediciones incompletas activas ni fragmentos fuera de límite.
- 78.411 vectores/384 dimensiones contrastados uno a uno con caché: sin diferencias.
  IDs vigentes coinciden, sin duplicados. Snapshot reutilizado; no reconstrucciones.
  Hash de FAISS sin cambios. Registro: `docs/evaluacion/integridad.json`.
- Banco fijo: 280 preguntas distintas, 220 desarrollo y 60 finales, grupos sin
  solapamiento. Hashes en `evaluacion/manifest.json`; no regenerarlo/sobrescribirlo.
- Referencias numéricas se contrastan con CSV/XLSX originales (lexemas, sin float).
  Cálculos independientes del motor. Referencias documentales asistidas contrastadas
  con páginas físicas/HTML originales; positivas conocidas, no exhaustivas.
  No se inventan qrels por título ni por recuperar un documento parecido.
- 155 pruebas Python (incluidas las nueve nuevas) pasan en 11,481 s.
  Comparación local de 30 preguntas × 3 métodos terminada; se ampliará a las dos
  mixtas con referencias contrastadas. Ninguna búsqueda de este bloque usa Groq.

## Ejecución real y permisos

La revisión automática bloqueó inicialmente el lote por falta de autorización
expresa del volumen de extractos. El usuario confirmó después en el chat:
«Sí, autorizo el banco completo con esas condiciones»: hasta 280 preguntas,
único GPT-OSS-120B, solo extractos permitidos y cuota gratuita. La ejecución
autorizada de desarrollo está en curso. No se sortearon las protecciones.

CLI: `.venv\Scripts\python.exe -X utf8 -B scripts/evaluar_rag.py --ejecutar`.
Una instancia real aislada reutiliza los índices y pesos existentes; utiliza
`outputs/evaluacion_intensiva/baseline_v1/conversaciones.sqlite3`, NUNCA el historial
personal. No iniciar otra instancia mientras siga activo el proceso anterior.
La aplicación personal del BAT sigue escuchando en 127.0.0.1:8000 (PID31916).

Resultados atómicos por pregunta: `outputs/evaluacion_intensiva/baseline_v1/resultados/`.
Intentos/cuotas: subcarpeta `intentos/`; UUIDs de solicitudes/grupos persistidos.
La caché de etapas del motor es en memoria (cinco minutos): conserva etapas en
reintentos del mismo proceso, pero no garantiza recuperarlas tras perderlo.
Se omiten por defecto todos los resultados terminales ya guardados.
Los grupos temáticos se ejecutan como conversaciones; los seguimientos conservan
su orden. Los grupos finales son distintos. No son observaciones IID ni se
calculan intervalos de confianza que presupongan independencia entre turnos.

El registro `llamadas.jsonl` separa usage real de etapas reutilizadas. El motor
puede conservar usage lógico de etapas cacheadas: no sumarlo como consumo nuevo.
Una interrupción antes de persistir un intento puede dejar consumo no informado;
el informe no equivale al panel de facturación de Groq.

Al llegar a TPD/RPD remoto se detiene; límites de minuto esperan con el mismo UUID.
`continuacion.json` registra la siguiente pregunta. No reiniciar para eludir cuota.
Consultar el estado real y el último log, no inferir finalización del proceso.

## Comandos de continuidad

```powershell
# Sin red: verifica banco y muestra el plan.
& .\.venv\Scripts\python.exe -X utf8 -B scripts\evaluar_rag.py
# Preparación de celdas que aún no tengan referencia; no utiliza Groq.
& .\.venv\Scripts\python.exe -X utf8 -B scripts\preparar_referencias_evaluacion.py
# Preparar/anotar documentos solo tras revisión de las páginas y condiciones.
& .\.venv\Scripts\python.exe -X utf8 -B scripts\preparar_candidatos_documentales_evaluacion.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\anotar_referencias_documentales_evaluacion.py
# Comparación local de recuperación, sin Groq ni embeddings de corpus nuevos.
& .\.venv\Scripts\python.exe -X utf8 -B scripts\evaluar_recuperacion_local.py
# Reanudar consultas: omite resultados existentes; usa la misma revisión congelada.
& .\.venv\Scripts\python.exe -X utf8 -B scripts\evaluar_rag.py --ejecutar
# Informe automático: solo relee resultados; no repite preguntas.
& .\.venv\Scripts\python.exe -X utf8 -B scripts\informe_evaluacion.py
```

La partición final está bloqueada hasta completar desarrollo. Requiere además
`--particion final --final-congelado`; nunca usar sus respuestas para ajustar.
Casos con referencia aún insuficiente se dejan pendientes, no se califican como
aciertos ni se ejecutan fingiendo un gold. Algunas anotaciones de controles
temporales admiten discusión: «futuro fuera de alcance» y «sin evidencia» pueden
ser respuestas seguras distintas. Revisar la etiqueta antes de llamarlo error.

## Hallazgos iniciales y trabajo restante

Las dos preguntas del usuario (pelo y suma abstracta) se clasificaron fuera de
ámbito en conversaciones aisladas. No se ha modificado el intérprete ni se puede
afirmar que el error anterior esté corregido en todos los contextos.
Q0008 se abstiene pese a existir una referencia local verificada sobre transmisión
internacional de la depresión. La traza muestra que la referencia no entra en
el top8: no confundirlo con ausencia del corpus ni culpar automáticamente al filtro
de validación, que rechaza contestar otra pregunta.

Pendientes: continuar ejecución hasta la cuota efectiva, completar referencias
que falten, métricas finales del bloque, revisión asistida de fallos, matriz de
cobertura, investigación oficial y plan de ampliación/optimización; pruebas completas,
seguridad y sincronización. Respuestas y extractos siguen privados y excluidos de Git.
