# Fase 5A — cierre con alcance parcial

Base: `b5d9fcf`. Checkpoint experimental recuperable: `529f896`, sincronizado.
Se ejecutaron exactamente las cinco consultas del alumno y tres variantes, una
vez cada una. No se repitió el baseline: las cinco respuestas previas se localizaron
en el historial local exacto y quedaron copiadas en `outputs/fase5a/v1/antes.json`.
No se leyeron preguntas finales ni se adquirieron fuentes o modelos.

## Cambios aplicados en producción

El módulo `descriptivo.py` calcula con Decimal valores iniciales/finales, balance
neto, extremos con fechas, mayores cambios consecutivos y giros descriptivos.
Las tasas se comparan en puntos porcentuales, sin confundirlas con precios
acumulados; los niveles admiten variación relativa con base positiva. No se
interpolan huecos ni se atribuyen causas. Las comparaciones identifican diferencias
en el último periodo común y la evolución entre extremos de cada territorio,
verificando compatibilidad. Tablas y gráficos conservan sus datos originales.
Los resultados derivados conservan fórmulas, precisión y observaciones utilizadas.

La presentación redondea normalmente a dos decimales; la aritmética utiliza los
valores originales antes de redondearlos. Países e indicadores tienen nombres
comprensibles; porcentajes y estimaciones OIT se presentan en español, manteniendo
el descriptor original de unidad en metadatos. Un dato no habilitado no origina
cálculos descriptivos.

Se reconocen gentilicios españoles e ingleses revisados y referencias a un país
anterior cuando hay contexto inequívoco. Una pregunta sobre consecuencias de un
acontecimiento y un indicador se clasifica como mixta. Con un único año explícito,
se propone una ventana descriptiva del año previo a cinco posteriores, acotada al
año actual y anunciada en la respuesta. Es una convención de exploración, no la
fecha real de finalización de una crisis ni una prueba de causalidad. Las carencias
de cobertura se siguen mostrando; no se inventan valores.

## Ensayo histórico no activado

Se ensayaron hasta cuatro afirmaciones (orientación de 80–150 palabras sin mínimo),
contextos de 2.400/2.800 caracteres, búsquedas separadas por episodio y diversidad
temática. Se conservaron permisos individuales, límites por obra y validación.
El ensayo no mejoró suficientemente la calidad y aumentó claramente la latencia.
**Se restauraron generación, contexto, selección de pasajes y validación históricos
al comportamiento de b5d9fcf.** La función experimental de facetas queda identificada
como no utilizada por producción; su integración completa está en el checkpoint.
No se ha aplicado una configuración fallida para aparentar respuestas más completas.

Las métricas siguientes son del ensayo `529f896`, no una nueva medición del flujo
histórico restaurado. En las rutas numéricas, los cambios finales solo traducen
unidades de presentación y protegen datos no habilitados; no cambian sus valores.

| Consulta del alumno | Antes | Ensayo 5A | Decisión |
|---|---|---|---|
| Consecuencias de la I Guerra Mundial para Europa | Dos frases, una fuente; 31,8 s | 76 palabras, 51,66 s; sigue centrada en lo monetario y usa un hecho español de pertinencia dudosa | No aprobar mejora histórica; restaurada |
| Diferencias petróleo 1973/1979 | Abstención; 33,6 s | Abstención, 57,90 s | No resuelto; ensayo retirado |
| Inflación española 2010–2023 | Solo tabla y gráfico | Análisis de 14 valores, 0,087 s, sin LLM | Aplicado |
| Crisis de 2008 y desempleo español | No reconocía España ni la pregunta mixta | España reconocida, ventana 2007–2013 y siete valores; ensayo mixto completo 48,39 s | Interpretación y análisis aplicados; generación experimental retirada; no se ha repetido la consulta tras restaurarla |
| PIB real: España, Alemania, Francia | Solo series; 0,2 s | Análisis de tres series y comparación escrita, 0,093 s, sin LLM | Aplicado |

Ejemplos reales del análisis numérico: inflación española 1,80 % en 2010 y 3,53 %
en 2023; mínimo −0,50 % en 2015 y máximo 8,39 % en 2022. El cambio entre extremos
es 1,73 puntos porcentuales. Desempleo español: 8,23 % en 2007 y 26,09 % en 2013,
aumento de 17,86 puntos porcentuales. Las cifras son las de las fuentes descargadas,
no una actualización web. En 2023, las series de crecimiento del PIB real registran
España 2,46 %, Francia 1,44 % y Alemania −0,87 %: la diferencia entre extremos
geográficos es 3,33 puntos porcentuales. Las referencias completas permanecen en
los resultados privados y los metadatos bibliográficos de `resultados.json`.

Variantes, sin ampliar el banco:

- **1929/2008:** abstención, 59,89 s. El contexto sí incorpora fechas de ambos
  episodios. Las cuatro afirmaciones fallan atribución o concordancia de cifras
  con su pasaje; después el control comparativo bloquea la salida. El fallo no
  puede atribuirse únicamente a falta de recuperación: también hay generación
  y vinculación de citas deficientes.
- **Reformas chinas:** respuesta de 43 palabras en 61,04 s, centrada en relaciones
  China–África, no en el papel del comercio e inversión en las reformas internas.
  Fallo de foco en recuperación/selección y generación. Dos afirmaciones adicionales
  fueron rechazadas; la existencia de citas no convierte la respuesta en pertinente.
- **Desempleo francés 2015–2023:** análisis determinista, 0,077 s; extremos,
  máximos/mínimos, cambios y ausencia de causalidad estadística automática.

## Verificaciones y bloqueo

71 pruebas dirigidas de componentes correctas (incluyen regresión relevante).
Contraste de 45 observaciones con originales y 18 cálculos con un oráculo Decimal
independiente: todos coinciden. El hash de FAISS sigue siendo
`01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`.
No se generaron embeddings documentales ni se ejecutaron scripts de ingesta.
El corpus se reutiliza sin escrituras. No se modifican frontend, licencias,
credenciales, enunciado ni las cuatro eliminaciones ajenas.

**Bloqueo histórico:** para ofrecer 80–150 palabras fiables hace falta resolver
selección temática, alineación afirmación/pasaje y validación de comparaciones;
aumentar contexto o longitud no lo resuelve. Su investigación adicional excede el
ensayo limitado solicitado. Se detiene aquí, sin nuevas inferencias ni relajación
de los controles para forzar respuestas. Tampoco se alcanza el objetivo de veinte
segundos; no se declaran mejoras históricas demostradas ni preparación suficiente
para la defensa. La precarga del ensayo duró 70,66 s, aparte de los tiempos de consulta.

Las respuestas completas, evidencias enviadas, pasajes seleccionados, tiempos y
limitaciones se conservan en `outputs/fase5a/v1/` privado. La configuración congelada
impide mezclar ejecuciones distintas. El resumen público identifica la configuración
experimental y su retirada; los resultados previos no se sobrescriben.

Comprobación final del lanzador: /, /api/salud y /api/openapi.json responden HTTP 200; /api/preparar confirma el motor preparado con qwen3.5:4b y recuperación exclusivamente local. Registro: http.json. Aplicación disponible en http://localhost:8000. No se repitieron preguntas para esta comprobación.
