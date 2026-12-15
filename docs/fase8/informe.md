# Fase 8 — recuperación documental y generalización

15 de diciembre de 2026. Base `141d958`. Primer checkpoint sincronizado `aa5c56b`.

**Resultado: mejora medible de recuperación, sin mejora suficiente de las respuestas completas.**
Se conserva el motor estable en la aplicación. El candidato queda disponible para experimentación
explícita, sin activación automática. No se considera resuelto el problema histórico.

## Cambios realizados

- Expansión local ES/EN con recursos FreeDict completos y fijados por revisión y SHA.
  Se invierte English–Spanish y se combina con Spanish–English: 92.636 lemas/expresiones
  españolas, frente a los 4.484 del primer recurso. Es expansión de términos, no traducción
  oracional ni conocimiento económico generado. No se construye un diccionario de respuestas.
- FTS por grupos OR, consultas semánticas originales y expandidas, subconsultas por años
  explícitos y facetas generales (causas, políticas, cambios). Los alias editoriales previos
  se conservan; no se añaden respuestas del banco. Los decenios ambiguos conservan alternativas
  de siglo, sin inventar fechas de acontecimientos.
- Índice adicional de **145 títulos reales** con E5 Small; búsqueda jerárquica de pasajes
  dentro de documentos candidatos, combinada con búsqueda global y RRF. **No se recalculan
  los 79.537 vectores originales.** Se usa el reranker local existente.
- Selección de extractos literales por conceptos de consulta y título, diversidad y complementariedad,
  con frecuencia documental calculada solamente sobre documentos autorizados. Preferencia temporal
  suave basada en el cuerpo, nunca identificación del periodo histórico por la fecha de publicación.
- JSONL real del esquema contextual existente: texto canónico, representación para búsqueda,
  título, sección cuando existe, institución, páginas/offsets, periodos editoriales y SHA.
  No se inventan subtítulos ni se completa `seccion: null` con texto generado.
- Adaptador experimental `MotorDocumental`, una sola generación local, sin thinking,
  con referencias por párrafo. Se conserva el validador determinista anterior, con una corrección
  genérica para reconocer «U.S.» como Estados Unidos. No se añade revisor semántico.

Los datos lingüísticos están excluidos de Git. Spanish–English es GPL-2.0-or-later;
English–Spanish procede de WikDict/Wiktionary, CC BY-SA 4.0. Configuraciones y scripts registran
procedencia, avisos y huellas; si se redistribuyen los derivados deben conservarse las condiciones
de ambos recursos. La adquisición es previa, independiente del funcionamiento del asistente.
Los scripts reutilizan los ficheros locales y permiten reproducir las versiones fijadas.

## Comparación de recuperación

24 consultas, 12 grupos de preguntas y reformulaciones, corpus completo autorizado.
Positivos de desarrollo y diagnósticos ya contrastados; no se utilizan las 60 reservadas.
Las parejas están correlacionadas: no son 24 ensayos independientes de generalización.

| Estrategia | Recall@5 | Recall@10 | Recall@20 | MRR@20 | Documento en top20 | Anclas en contexto | Mediana s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Estable | 23,26% | 28,82% | 32,99% | 0,2362 | 83,33% | 18,75% | 9,17 |
| Bilingüe global, léxico pequeño | 21,53% | 29,17% | 29,17% | 0,2282 | 75,00% | 22,92% | 15,57 |
| Bilingüe + títulos, léxico pequeño | 21,18% | 28,82% | 28,82% | 0,2698 | 85,42% | 25,00% | 4,03 |
| Léxico ampliado + facetas + títulos | 27,43% | 39,24% | 39,24% | 0,2668 | 87,50% | 27,08% | 8,62 |
| Anterior + selección conceptual | 27,43% | 39,24% | 39,24% | 0,2668 | 87,50% | 27,08% | 8,93 |

Recall macro sobre **pasajes positivos conocidos**, no exhaustivos. Documento en top20 es
recall de documentos entre los veinte fragmentos, no un ranking independiente de documentos.
MRR se corta a veinte en todos los modos. Anclas exige texto normalizado literal dentro del
extracto y un ID positivo: no acredita respaldo semántico ni que se respondan todos los aspectos.
Las anclas ausentes del fragmento canónico anotado se registran, sin quitar casos del denominador.
Los tiempos comparten cachés y no son un benchmark aislado. La última fila suma recuperación
guardada y reselección determinista, sin repetir embeddings/reranking; no es una ejecución nueva completa.

La ampliación aumenta Recall@20 **6,25 puntos porcentuales** y la cobertura literal de anclas
**8,33 puntos**. La selección conceptual mantiene las métricas agregadas y conserva dos pasajes
complementarios de Dawes; no demuestra una mejora general por sí sola. La primera expansión pequeña
no mejora el recall y no se presenta como un éxito. Las últimas variantes combinan cambios:
no se atribuye toda la ganancia únicamente al diccionario.

## Dónde se pierde la evidencia

La [traza de las 24 consultas](trazas_recuperacion.md) diferencia ramas, fusión, recorte,
reranking y contexto. Los registros privados incluyen además unidades, puntuaciones y consultas.

- **Reparaciones en español (D1_a):** la semántica original encuentra 0/4 positivos;
  las ramas de títulos encuentran 3/4 y FTS 4/4. RRF los conserva, pero el recorte pierde uno;
  top20 conserva tres y el contexto dos. Frente a 0/4 en la versión estable, hay una mejora real.
  La ventana introductoria acaba antes de impago, Ruhr e hiperinflación, aunque esos hechos están
  más adelante en el mismo fragmento. Se añade un distractor de la Segunda Guerra Mundial.
- **Gran Depresión (D2_a):** la expansión encuentra 3/3 frente a cero en la rama original;
  top20 conserva tres, contexto dos y solo una de las dos anclas. Las medidas contracíclicas
  no llegan al contexto: no es ausencia documental. En la reformulación D2_b, tres positivos llegan
  al reranker, dos a top20 y uno al contexto, sin las anclas esperadas.
- **Cadenas de valor (Q0029_a):** FTS sí localiza el positivo, pero se pierde antes del reranker.
  Se recupera el documento correcto sin el pasaje anotado. La reserva jerárquica/top48 aún favorece distractores.
- **Reconstrucción (Q0019_a):** el positivo conocido no entra en ninguna rama; en la reformulación
  sí entra por FTS pero se pierde en el recorte. Son fallos distintos; no se resuelven cambiando el generador.
- **China y pandemia:** varios positivos entran por FTS y desaparecen al recortar o rerankear.
  Hay otros extractos útiles no anotados: el recall conocido no equivale a pertinencia exhaustiva.
- **Bretton Woods, consulta generativa:** llega una introducción sobre Nixon y la paridad,
  pero no el pasaje que explica suspensión y flotación. El generador, además, invierte una condición
  de ajuste que sí estaba explícita en otra evidencia.

No se amplía el corpus: los fallos más claros tienen evidencia existente. No hay un diagnóstico
exhaustivo de cobertura histórica mundial ni justificación para descargar más indiscriminadamente.
La interpretación aún usa traducciones de términos polisémicos y vocabulario poco informativo;
las facetas generales no garantizan cubrir ambas mitades de preguntas de causas y políticas.

## Validación generativa real

Configuración congelada **antes** de las ocho llamadas: `contexto_conceptual`, E5 Small,
FAISS + FTS5 + títulos, máximo cuatro extractos y 3.200 caracteres (con límites de cada obra),
Qwen `qwen3.5:4b` precargado, thinking desactivado, contexto 4096, salida máxima 512,
ocho hilos, seed 42. Una llamada por pregunta; sin traducción generativa ni validación semántica adicional.

| ID / tema | Revisión completa | Recuperación s | Generación s | Total s |
|---|---|---:|---:|---:|
| Q0038 — Liquidez del BCE en 2008 | Parcial | 15,78 | 38,89 | 54,87 |
| Q0058 — Plan de Estabilización de 1959 | Parcial | 16,53 | 37,40 | 54,06 |
| Q0067 — Adhesión española a la CE | Parcial | 14,04 | 50,93 | 65,10 |
| G4 — Petróleo, 1973 frente a 1979 | Incorrecta | 19,09 | 38,75 | 58,01 |
| G5 — Reparaciones de los años veinte | Incorrecta | 1,51 | 34,92 | 36,59 |
| G6 — Sistema tras Bretton Woods | Incorrecta | 5,39 | 40,45 | 46,02 |
| G7 — Gran Depresión y políticas | Parcial | 2,30 | 50,02 | 52,57 |
| G8 — Reformas y comercio en China | Incorrecta | 40,48 | 25,38 | 66,17 |

**0 correctas, 4 parciales, 4 incorrectas, 0 abstenciones completas**; no es una evaluación definitiva
del sistema ni una estimación poblacional. Revisión asistida contra contexto, sin adjudicación independiente.
Se penalizan errores materiales de referencia aunque la afirmación aparezca en otro pasaje recibido.
El estado interno `parcial` de las ocho respuestas no es su calificación de corrección.
Cinco preguntas no se utilizaron para ajustar esta recuperación; algunas ya eran conocidas de fases anteriores.

[Las ocho preguntas, respuestas completas, salidas brutas, limitaciones, citas y comparaciones anteriores](respuestas_completas.md).
[Resultados y tiempos exactos](resultados_generacion.json). **6.993 tokens de entrada y 1.721 de salida**.
Medianas: recuperación 14,91 s; generación 38,82 s; total 54,47 s. No se alcanza el objetivo de 10–20 s.
Preparación fría del índice adicional: 67,51 s, separada del tiempo por pregunta.
La carga de otras aplicaciones y presión de memoria se observaron, pero no se ha aislado su efecto causal.

Comparaciones reutilizadas, sin repetir inferencias: reparaciones pasa de una respuesta incorrecta
sin evidencia pertinente a otra incorrecta con fuente pertinente; China pasa de parcial (221,53 s)
a incorrecta bajo revisión de citas (66,17 s); el candidato mapeado de fase 7 respondía Bretton Woods
correctamente en el alcance revisado (53,66 s), mientras el candidato actual es incorrecto (46,02 s).
Las configuraciones y cargas cambian: no son mejoras de velocidad demostradas ni comparaciones aisladas.

## Pertinencia, aspectos y errores posteriores

- BCE: hay evidencias sobre bloqueo mayorista, Lehman, demanda de liquidez y límites de las medidas;
  la respuesta publicada pierde el detonante y solo desarrolla medidas/límites. No basta recuperar cuatro pasajes.
- Estabilización: contexto suficiente sobre inflación, divisas, ineficiencia y apertura; la respuesta pierde divisas
  y paridad y mezcla referencias. La lectura literal de monedas genera descartes que requieren revisión.
- Adhesión: comercio cuantificado sí; convergencia y estabilidad aparecen como epígrafes o cuestiones de investigación,
  sin sus resultados. Se mezcla el párrafo introductorio con la cita de periodización.
- Petróleo: dos extractos comparan efectos; el de reservas no es una comparación causal de las crisis.
  El modelo confunde G10 con países ajenos al G10 y transforma una observación provisional en conclusión general.
- Reparaciones: dos de tres extractos son pertinentes, uno no; faltan los mecanismos y efectos más explicativos.
  El modelo confunde el sujeto de las deudas y mezcla cifras entre P1/P2. La limitación afirma una falta excesiva.
- Bretton Woods: evidencia suficiente para el diseño, insuficiente en el contexto para el final; además se invierte
  una condición recibida. Es un error generativo independiente de la omisión de contexto.
- Depresión: tres extractos aportan antecedentes/causas; otro describe efectos sobre política exterior.
  Falta la faceta de medidas de combate. Se endurece la cautela causal del original.
- China: dos pasajes útiles sobre reformas y transformación, pero comercio solo aparece de forma tangencial.
  El modelo cita P1 para agricultura que está en P2 y endurece «may»; el validador rechaza un segundo párrafo
  sustancialmente respaldado. No debe eludirse eliminando protecciones indiscriminadamente.

Estas anotaciones son cualitativas; no se inventa una métrica de precisión semántica o cobertura de aspectos
exhaustiva. Las anclas y el ID del documento no sustituyen esta revisión de la respuesta completa.

## Preservación, pruebas y funcionamiento

[Comprobaciones reproducibles](preservacion.json): corpus y FAISS principal conservados, documentos autorizados
verificados por SHA/ID, literalidad y offsets de los extractos guardados, configuración experimental congelada.
Se mantienen **283 documentos, 31.929 páginas, 79.537 fragmentos vigentes/vectorizados y
10.704.424 observaciones vigentes**. SQLite ocupa 5.912.801.280 bytes. Las tablas históricas
incluyen también versiones inactivas (79.915 fragmentos y 10.789.102 observaciones): no deben
confundirse esos totales con el corpus activo. Se comprueban 526 extractos de checkpoints.
Las consultas, extractos y respuestas privadas quedan en `outputs/fase8`, excluidos de Git.
Un [JSONL real de una fuente CC0](ejemplo_jsonl_cc0.json) muestra texto canónico completo frente a ventana seleccionada,
normalización exclusiva de búsqueda, `seccion: null`, offsets y distinción entre metadatos editoriales y hechos históricos.
El resto de JSONL no se redistribuye sin aplicar sus condiciones.

Regresión: **258 pruebas Python** superadas antes de añadir dos contratos nuevos; las **8 de fase 8**
(seis ya incluidas y dos nuevas) pasan después. Total: **260 pruebas distintas comprobadas**, sin repetir toda
la batería. Frontend: **10/10**; no se modifica. Los nuevos contratos comprueban revocación, saldo incierto,
límites por consulta y obra, un original por contexto y conservación literal. Las pruebas no certifican calidad histórica.

No se modifican almacenamiento, operaciones cuantitativas, frontend, permisos, configuración E5 ni las evaluaciones
anteriores. No se utilizan Groq, servicios de pago, nuevos modelos ni las 60 preguntas finales.
El lanzador se restaura con el motor estable; véase [comprobación HTTP](http.json).
Las cuatro eliminaciones antiguas quedan fuera del commit, sin restaurarlas ni alterarlas.

## Decisión y siguiente intervención recomendada

No promover `MotorDocumental` a producción. `config/recuperacion_fase8.json` conserva `activo:false`;
la fábrica productiva no se modifica ni lee ese indicador: la opción experimental se instancia explícitamente.
La mejora de recall es útil, pero el criterio de aceptación exige una mejora de respuestas que **no se demuestra**.

Prioridad 1: conservar por faceta los pasajes explicativos encontrados antes del recorte, y seleccionar ventanas
que contengan mecanismo y consecuencia, no solo el primer párrafo del documento. Usar estas trazas para localizar
la pérdida; no reconstruir FAISS por defecto. Prioridad 2: un experimento pequeño y aislado de vinculación
afirmación–pasaje, condiciones/modalidades y falsos rechazos del validador con los contextos ya guardados.
No añadir otro validador LLM ni aumentar modelos sin demostrar una ganancia. Prioridad 3: solo ante un fallo
persistente de candidatos, evaluar representación contextual/secciones en un índice alternativo incremental.
El límite de generación y la calidad de contexto son problemas simultáneos; más documentos o velocidad
no corrigen por sí solos las atribuciones y relaciones invertidas.

## Reproducibilidad y checkpoints

Desde la raíz, con el Python de `.venv` y sin volver a generar:

```powershell
.\.venv\Scripts\python.exe -X utf8 -B scripts/resumir_recuperacion_fase8.py
.\.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase8.py
.\.venv\Scripts\python.exe -X utf8 -B scripts/verificar_fase8.py
.\.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s tests -p test_fase8.py -v
node --test tests/frontend.test.mjs
.\iniciar_app.bat
```

`outputs/fase8/seleccion.json` conserva hashes previos a generación; `llamadas.json` reserva cada solicitud antes
del HTTP y evita repetirla, incluso ante interrupciones. Ocho resultados y sus JSONL/contextos están guardados.
Los scripts de recuperación conservan checkpoints por consulta/estrategia. No ejecutar de nuevo los generativos
para reconstruir informes; estos se regeneran únicamente desde los resultados existentes.
