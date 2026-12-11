# Fase 5B — resultado experimental y decisión

11 de diciembre de 2026. Base: `e18185f`. Checkpoint del bloque 1: `72044f2`.
**Se conserva E5 Small y el índice estable. No se demuestra una mejora histórica
global ni se activa el prototipo contextualizado.** Los cambios cuantitativos de
5A, el frontend, el corpus, los permisos y Qwen 3.5 4B permanecen intactos.

## Qué se ha implementado y probado

- Representación JSONL privada que separa texto original citable, metadatos y
  entrada E5. Conserva documento, SHA del archivo, página, offsets, autor cuando
  está confirmado, institución, idioma, URL y permisos. Los años y términos son
  menciones literales, no periodos históricos inferidos. La fecha editorial va aparte.
- Limpieza exclusiva para búsqueda: espacios y saltos artificiales, guion blando,
  márgenes idénticos repetidos y unión de guion de final de línea solo si la palabra
  completa se encuentra en la obra muestreada. No se corrige ortografía adivinando.
- Hijos de aproximadamente 240 tokens, con preferencia por párrafos y frases,
  sin cortar palabras y con límites comprobados por tokenizador. Padres de página
  y vínculos estables. Las tablas potenciales se marcan, no se usan para cálculos.
- Prototipo de expansión de un vecino de la misma página/sección, máximo 448
  tokens por expansión y 1.100 en el conjunto. Ningún padre se envía al LLM.
- Descarga única de E5 Base oficial, revisión
  `d128750597153bb5987e10b1c3493a34e5a4502a`, hashes verificados, 768 dimensiones.
  Licencia [MIT, repositorio oficial](https://huggingface.co/intfloat/multilingual-e5-base/tree/d128750597153bb5987e10b1c3493a34e5a4502a).
  Modelos cargados secuencialmente; prefijos `query:`/`passage:`, mean pooling,
  normalización L2, float32, producto escalar y rechazo de truncamientos.
- Scripts reanudables con bloques atómicos y configuración congelada. FAISS se
  serializa mediante pathlib para evitar su problema de rutas Unicode en Windows.

Son componentes experimentales aislados. No se atribuye al backend una función que
no esté activada. La selección de secciones por heurística **no queda aprobada**:
se corrigió un caso de fila contable terminada en cifras, pero otras filas
numeradas todavía pueden confundirse con títulos y arrastrarse a la página siguiente. Es una razón concreta para rechazar la incorporación automática de B/D.
No se eliminan índices, bibliografías, párrafos cortos o duplicados por simples
heurísticas: pueden contener evidencia legítima. Tampoco se corrigen columnas o
tablas arbitrariamente. Se reutilizan las extracciones previas: pypdf general y
la excepción PyMuPDF revisada de EC 2009, documentada en fase 4. No se amplía esa
excepción ni se integra la herramienta AGPL en el backend.

## Diseño y resultados

24 consultas españolas: veinte mínimos previamente anotados en desarrollo y cuatro
diagnósticos abiertos sobre los fallos históricos. Veintinueve documentos autorizados,
diez distractores elegidos sistemáticamente antes de ver rankings; 104 páginas en
español e inglés; 296 fragmentos actuales y 436 hijos contextualizados. Misma muestra y K para A/B/C/D. Los cuatro diagnósticos sin gold
no se contabilizan como aciertos. No se utiliza el banco final.

La revisión v3 corrigió además el muestreo de HTML: los fragmentos con página PDF
nula estaban ausentes de A/C. Se comprobaron los mismos 29 documentos efectivos en
ambas estrategias y los 732 textos de entrada. V2 y el checkpoint preliminar se
conservan íntegros; las métricas de esta tabla son exclusivamente de v3.

Los positivos se comparan por contenido original, ancla y cobertura contigua de al
menos 70 % de la unidad factual anotada; no por un identificador de chunk antiguo ni
por pertenecer al documento correcto. Es un mínimo conocido, **no una certificación
de suficiencia para toda la pregunta ni un gold exhaustivo**. Las evidencias nuevas
no anotadas no se declaran incorrectas. La muestra está enriquecida con páginas
positivas; un chunk antiguo puede terminar en la página contigua. No extrapolar al
corpus completo ni comparar directamente con los 13 casos de la fase 4.

| Configuración | Vectorial R@5 / R@10 | Híbrida R@10 | Reranking R@5 / R@10 | MRR@10 tras reranking |
|---|---:|---:|---:|---:|
| A: actual + Small | 40 % / 65 % | 70 % | 65 % / 70 % | 0,494 |
| B: contextual + Small | 35 % / 60 % | 55 % | 60 % / 75 % | 0,370 |
| C: actual + Base | 45 % / 65 % | 70 % | 70 % / 75 % | 0,543 |
| D: contextual + Base | 40 % / 50 % | 45 % | 60 % / 75 % | 0,370 |

R@K significa recuperación de la unidad mínima conocida, una por consulta. La
búsqueda léxica sola alcanza R@10 de 15 % en las cuatro configuraciones. La comparación
controlada usa 64 candidatos por rama y reranking de 32, igual para las cuatro
configuraciones; **el backend estable conserva sus 64 candidatos de reranking**.
No se confunden la ablación simplificada y la ruta completa de producción.

C añade un único mínimo a A tras reranking, Q0001, sin pérdidas a K=10; en vectorial
e híbrida gana Q0046 y pierde Q0004. Es una señal favorable a Base, insuficiente para
justificar por sí sola la migración. En recuperación cruzada español→fuentes inglesas,
A alcanza 6/12 mínimos y B/C 7/12; en fuentes españolas las cuatro alcanzan 8/8.
No es una evaluación de todas las lenguas del modelo.

El tamaño no explica por sí solo el problema: los 20/20 mínimos son representables
íntegramente bajo el criterio del experimento en algún chunk de A, frente a 18/20
en B. Q0007 y Q0013 no caben con la cobertura mínima exigida en un único hijo. La expansión parent-child aumenta
la cobertura del contexto top3 de 8 a 9 mínimos en B y en D. No es una mejora
suficiente para adoptar la estrategia. Tres primeros fragmentos: unos 1.084 tokens
en A frente a 695 en B tras reranking, pero menos contexto no implica mejor evidencia.

### Coste medido

Small: consulta precargada mediana 16,66 ms; primera consulta tras cargar pesos
32,49 ms. Base: 47,79 ms y 179,30 ms, respectivamente. Pico del proceso de embeddings:
aproximadamente 1,39 GB con Small y 2,14 GB con Base. Son RAM del proceso, no total
del portátil ni suma con Ollama. Base añade 1,135 GB de archivos locales privados.

La revisión final reutilizó 224 vectores compatibles en A/C y 324 en B/D,
comprobando revisión del modelo y cadena exacta de entrada. Tiempos de completar
los bloques: A, 72 vectores nuevos en 7,37 s; B, 112 en 8,13 s; C, 72 en 20,38 s;
D, 112 en 21,32 s. Incluyen lectura de cachés: no son tiempos de indexación completa.
Las mediciones preliminares sin caché se conservan en v2, pero no se mezclan con
los resultados finales corregidos. Parte de las comprobaciones locales coincidió
con Base. El reranker reutiliza numerosos pares, por lo que su latencia final no
es un benchmark frío ni demuestra una ventaja intrínseca de C/D.
`comparacion.json` y `diagnostico.json` conservan mediciones y denominadores.

## Ejemplo real y limitación estructural

Federal Reserve Board, informe de 1918, página 21, narrativa registrada de dominio
público. Extracto original: “the net expansion in note issues has been due largely
to the discount”. El PDF y la cita original no cambian. La entrada experimental
añade `passage: Annual Report of the Federal Reserve Board 1918`, normaliza espacios
y conserva en campos separados página 21, institución, años mencionados 1917/1918,
procedencia y licencia. No convierte el año del título en periodo de cada afirmación.

La inspección detectó `7. All other resources, net 17` como una fila contable
mal clasificada como sección en v2. Se corrigió ese patrón y se repitieron solo
bloques afectados. Aun así, v3 puede heredar otra fila, `6. 5 per cent redemption
fund against Fed`: la heurística continúa sin acreditar una sección verdadera.
Es un defecto explícito del candidato, no un metadato verificado ni una cita.
Por eso no se promueve a producción. Los JSONL completos, originales y entradas
exactas están solo en `outputs/fase5b/v3/`; no se publica el corpus en GitHub.

## Diagnóstico histórico y validación reducida

La evidencia puede perderse en varias etapas; ampliar dimensión o contexto no
subsana automáticamente su selección ni su fundamentación. Los fallos de 5A se
conservan: 1929/2008 y 1973/1979 llegaron a tener ambos episodios en contexto, pero
falló la vinculación de afirmaciones/cifras a citas y el control comparativo bloqueó
la salida. China desvió el foco hacia África. No se repiten esas generaciones ni
se atribuyen sus resultados a una configuración nueva.

Tres generaciones reales con la configuración estable; H1/H2 son preguntas distintas
de las utilizadas para ajustar la muestra, aunque no un test independiente ciego.

| Caso | Resultado inspeccionado | Total | Prompt / generación |
|---|---|---:|---:|
| H1: competencia empresarial tras entrar España en la CEE | Parcial: dos referencias y afirmaciones respaldadas, pero explicación demasiado genérica del mecanismo competitivo | 30,84 s | 13,78 / 9,51 s |
| H2: integración regional e industria africana | Abstención pese al mínimo conocido y autorizado en el corpus | 16,47 s | 6,32 / 2,47 s |
| M1: crisis de 2008 y desempleo español | Parcial: conserva análisis 2007–2013 y una frase histórica válida; otra afirmación se rechaza por cifra no respaldada | 20,58 s | 7,71 / 8,95 s |

Precarga separada: 43,38 s. El objetivo de 10–20 s para respuestas históricas completas
no queda demostrado; H2 es rápida porque se abstiene. `validacion.json` desglosa
embedding, FAISS, FTS5, reranking, selección de contexto, prompt, generación y validación.
Los resultados íntegros, extractos y referencias están en la salida privada. H1/H2
carecen de una medición previa pareada. M1 de 5A usó otra generación experimental:
su tiempo de 48,39 s no permite atribuir causalmente una mejora a esta fase.

**Localización exacta de H2, sin otra generación:** el mínimo conocido
`3799791937782726069`, documento `4178871569596892734`, está autorizado, llega al
conjunto de candidatos y queda en posición 12 tras reranking, pero desaparece tras
la selección de diversidad top16. El contexto final incluye otros dos pasajes de
la obra, ninguno con la relación solicitada. El fallo localizado está en ranking
y selección/diversidad, antes del generador; no en ausencia de corpus ni en un veto
de permisos. No se relajan esos permisos para corregirlo. Traza: `abstencion.json`.

## Decisión, estado y reproducción

Se conserva A. No hay reconstrucción pendiente ni orden para reemplazar el índice:
la ventaja medida de Base es pequeña y la alternativa contextual tiene defectos
estructurales demostrados. No se descarga otro candidato. El índice activo conserva
79.537 vectores y el SHA256 `01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`.
Tres embeddings recalculados de A coinciden con los originales dentro de 4,48e-8.
SQLite se abrió en lectura para el experimento; no hubo ingesta ni cambios en sus
observaciones. No se modifican las cuatro eliminaciones antiguas.

Comando para reanudar los experimentos, sin recalcular bloques o consultas completos:

```powershell
Set-Location 'C:\4 año carrera\jacinto\caso 3 jacinto\trabajoRAGjuan'
& .\scripts\ejecutar_experimento_fase5b.ps1
```

Si una política o entrada cambia, las comprobaciones bloquean mezclar configuraciones.
No borre resultados para forzar una repetición. Para reproducir exactamente el bloque
1 debe usarse su código versionado; modelo Base y originales deben estar disponibles
localmente. Los pesos nunca se descargan al consultar. La descarga explícita autorizada
fue `python scripts/preparar_e5_base.py --descargar`.

76 pruebas dirigidas correctas y contraste del índice estable. La ejecución inicial
de pruebas quedó bloqueada dentro del sandbox; fuera de él completó en 6,26 s, sin
fallos. No hubo generaciones en esas pruebas. Quedan como prioridades documentadas,
sin iniciar otra fase: títulos/secciones fiables, preservación de unidades factuales,
selección de pasajes complementarios de una misma obra y ranking multilingüe. No se
declara el problema histórico resuelto ni se prepara todavía la presentación.

## Arquitectura real A/B de la profesora

**Proceso A activo:** PDF/CSV/TXT/Excel/JSON/HTML → extractores específicos y cachés
con páginas → limpieza canónica → SQLite documental y objetos JSON de metadatos
(`entrada_e5`, título, sección y referencias) → fragmentación vigente → E5 Small →
FAISS versionado. JSONL contextual y padres/hijos son una alternativa experimental,
no el artefacto activo. Las tablas económicas siguen su rama de normalización a
SQLite y cálculos Decimal, independiente de los embeddings documentales.

**Proceso B activo:** pregunta → interpretación determinista → consulta SQLite si
procede, y/o embedding E5 + FTS5 → RRF, expansión y reranking local de hasta 64
candidatos → diversidad y selección de extractos autorizados → selección de oraciones
con presupuesto → Qwen 3.5 4B local → validación de referencias, cifras y anclas →
respuesta y fuentes. La recuperación de conocimiento económico no usa red externa.

Comprobación final del lanzador: `/`, `/api/salud` y `/api/openapi.json` responden
HTTP 200; el motor está preparado en http://localhost:8000 con Qwen 3.5 4B y
recuperación exclusivamente local. Registro: `http.json`. Sin generaciones adicionales.
