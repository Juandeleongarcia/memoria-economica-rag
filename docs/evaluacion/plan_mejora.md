# Plan de optimización y ampliación

Propuesta posterior a la línea base parcial del 08/12/2026. **No implementada en
el motor ni autorizada como adquisición masiva en esta fase.** Diseño visual,
GPT-OSS-120B, permisos y recuperación local se conservan.

Actualización de diagnóstico del 09/12: priorizar además el alias territorial
«Rusia»→RUS para periodos/definiciones contrastados (sin asimilar URSS), la
contradicción entre intención histórica y aclaración decorativa (Q0038/Q0047),
pregunta original inmutable frente a expansión que ya redacta una respuesta
(Q0029) y lectura de reset de cuota frente al remaining mantenido 60 s.
Los fallos de JSON estricto (HTTP 400) deben medirse como errores técnicos,
con usage desconocido si el proveedor no lo aporta; no repetirlos silenciosamente.
Aplicar mejoras en otra revisión y comparar desarrollo, conservando esta línea base.

Añadir a la prioridad de resolución de entidades el productor original frente al
distribuidor: OIT/ILOSTAT dentro de WDI (Q0157/Q0158) no equivale a una descarga
directa OIT distinta. La metodología y la revisión permanecen explícitas.
Un experimento local pareado de glosario bilingüe mejora documentos conocidos en
seis de 16 casos de desarrollo, pero solo encuentra una ancla: respalda probarlo
junto a selección de pasajes, no afirmar que el RAG ya ha mejorado. No se activó.

| Orden | Cambio / objetivo | Comprobación y criterio para terminar | Riesgo / mitigación |
|---|---|---|---|
| 1 | Completar desarrollo y referencias: resolver casos sin gold suficiente, revisar controles discutibles, documentar cada causa. | Resultados persistidos para los 220; distinguir terminal técnico de respuesta válida; revisión humana de afirmaciones y abstención. Referencias anteriores a inferencia. | Cuota: bloques reanudables, no repetir resultados terminados, no activar plan de pago. No fingir que el conjunto parcial es representativo. |
| 2 | Corregir operación porcentual y contexto: heredar indicador, fecha, fuente/unidad del último resultado válido; clarificación no borra estado útil. | Q0271 y seguimientos con cambios de país/fecha, incluyendo casos donde realmente falta parámetro. Cálculo contra originales; PP solo para niveles porcentuales compatibles. | No completar parámetros nuevos por intuición ni usar respuesta generada como dato. Nueva revisión de desarrollo, no mezclar con baseline. |
| 3 | Respaldo por afirmación y evento: sujeto, relación, fecha, geografía, cobertura solicitada. Estado suficiente depende de aspectos respondidos, no de que existan tres frases/citas. | Q0013 debe rechazar reinterpretar Guerra Civil como financiación de WWII. Verificar también respuestas correctas para evitar sobreabstención. Revisión humana ciega cuando sea posible. | Verificador del mismo GPT correlaciona errores: combinar condiciones deterministas y revisión independiente, sin añadir otro LLM generativo. |
| 4 | Ranking global autorizado: fusionar todos los candidatos antes de cupo, deduplicar, diversificar país/periodo/aspecto y ventanas; verificar permisos al final y antes de salida remota. | Comparación pareada sobre qrels de desarrollo: documento y ancla top8, evidencias efectivamente seleccionadas, latencia, cobertura y citas. No perseguir solo una referencia conocida. | RRF entre lotes no es probabilidad calibrada; deduplicar por fragmento/obra y conservar rangos. No favorecer siempre España ni fragmentos de tercero. |
| 5 | Recuperación conceptual multilingüe y alias de datos existentes. | Consultas españolas sobre fuentes inglesas, inflación vs nivel IPC, PIB real/nominal/PPA, salario real/nominal, empleo/paro, stock/flujo y tipo oficial/mercado. Desambiguar definiciones reales. | OR léxico genera ruido; ampliar solo sinónimos económicos verificados, no hechos supuestos por el LLM. |
| 6 | Presupuesto de contexto por aspectos y cuota. | Medir si más diversidad o ventanas mejores superan el límite actual de cuatro extractos/unas tres afirmaciones, manteniendo límites individuales y citas por afirmación. | Contextos largos consumen cuota y pueden empeorar fidelidad. Primero selección; no subir límites indiscriminadamente. |
| 7 | Pequeño lote de adquisición P1 guiado por huecos confirmados. | Obras/datasets sin duplicar, licencia concreta compatible y trazabilidad; mejora nueva en preguntas de desarrollo sin perder exactitud ni seguridad. | Disponibilidad pública no autoriza Groq. No convertir versiones NC/ND, terceros o permisos inciertos en autorizados. |
| 8 | Ampliación por tandas y prueba final. | Integración incremental y evaluación de regresión por tanda; congelar candidato y ejecutar 60 finales independientes una vez para medir generalización. Documentar fallos finales sin reutilizarlos como desarrollo. | Coste y sesgo de demostración: no elegir solo preguntas que funcionen, ni confundir crecimiento del corpus con calidad. |

## Alias antes de nuevos archivos

Inventariar códigos nativos existentes, etiquetas originales y metodologías para:
productividad por trabajador/hora, empleo sectorial, salarios nominales/reales,
importación/exportación de bienes frente a bienes y servicios, apertura comercial,
inversión fija frente a inversión total, consumo privado/público, ahorro bruto/neto,
tipo nominal/efectivo/real y deuda bruta/neta. Para cada alias conservar unidad,
frecuencia, base, fuente, ámbito institucional y territorial. No colapsar conceptos
incompatibles por una etiqueta española común. ETD, BOE Millennium y muchas tablas
WDI ya integradas son el primer lugar de búsqueda. «PIB» a secas sigue requiriendo
precisión cuando no haya una definición acordada en contexto.

## Ampliación geográfica y temporal

- Historia mundial 1900–1945: mecanismos monetarios, financiación de guerras,
  patrón oro y transmisión internacional; mejorar uso de Fed/Bernanke existentes
  antes de seleccionar nuevos FRASER/NBER o libros OECD compatibles.
- 1945–1989: reconstrucción, control de cambios, energía, desarrollo y crisis de
  deuda. Distinguir Europa/América Latina/Asia/África y régimen político.
- España: República/Guerra Civil, transición/Moncloa y CEE con fuentes históricas
  identificadas; no sustituir un episodio por cualquier informe del BdE.
- China/India/África y economías en transición: documentos nacionales World Bank,
  OIT y estudios académicos licenciados; estadísticas comparables PWT/ETD si añaden
  información. URSS y Rusia no se intercambian como una única entidad estable.
- 1990–actualidad: crisis asiática, euro, 2008, deuda europea, COVID e inflación;
  publicaciones regionales/sectoriales que aporten mecanismos, no cien anuarios
  con el mismo relato. Marcar provisionalidad/estimación/previsión.

## Preparación incremental comprobada y límites de escala

Esta fase **no vuelve a reconstruir ni generar embeddings de corpus**. Se reutilizan
las pruebas reales previas `docs/incremental_real.json` (07/12: cinco fragmentos,
E5/FAISS reales, interrupción/reanudación, alta/cambio/baja/restauración/caché) y
`docs/idempotencia_indice.json` (08/12: encoder bloqueado, cero inferencias, hashes
sin cambios). No se presentan como una prueba nueva con miles de documentos.
La auditoría actual contrasta los 78.411 vectores y sus IDs contra SQLite/caché:
cero diferencias y sin duplicados. Las regresiones cubren IDs, revisiones y permisos.

Capacidad funcional existente: huellas de archivo, ediciones incompletas no activas,
caché de extracción/fragmentación, IDs deterministas, reutilización de embeddings
y snapshots de índice. Mantener el índice activo anterior hasta publicar una
actualización íntegra. Revisión/eliminación cambia vigencia y retira vectores; no
editar IDs para una supuesta coincidencia. Cambio de modelo/tokenizador es una
migración explícita, no una actualización incremental ordinaria.

No está acreditado rendimiento a miles de documentos ni carga multiusuario. Un
millón de vectores float32 de 384 dimensiones consume unos **1,536 GB decimales**
solo para los vectores, más IDs/índice, copias, caché y texto. Es una estimación,
no un benchmark. SQLite actual ocupa unos 5,87 GB y un integrity_check costó más de
14 minutos; no ejecutar escaneos completos en cada arranque ni paralelizar cargas
pesadas sin medir disco/RAM. La búsqueda exacta escala con el número de vectores.

Antes de una ampliación grande: medir lotes 100/500/1.000 en copia aislada, coste
por página, tasa OCR útil, RAM pico, espacio temporal, actualización/consulta y
recuperación ante interrupción. Comprobar añadir/cambiar/eliminar/revisar sin
embeddings repetidos, permisos por nueva versión, procedencia e idempotencia.
Conservar evidencias de que los IDs no cambian al reprocesar contenido idéntico.

## Cuotas y continuidad

La autorización del usuario cubre las 280 preguntas bajo cuota gratuita y permisos
vigentes; no búsquedas externas en consultas. El lote se detiene ante límite diario.
No programar reintentos para eludirlo. La caché actual de etapas es en memoria;
mejorarla de forma persistente sería una tarea posterior, con cifrado/control de
contenido si contuviera extractos y pruebas de exactly-once lógico. Hasta entonces
declarar consumo desconocido si se pierde una llamada antes de guardar su usage.

El informe completo y las métricas finales siguen pendientes hasta ejecutar lo
restante y revisar semántica. Ni los tests verdes ni una nueva descarga cierran esa
obligación. No se avanza a despliegue/presentación ni a cambios visuales.
