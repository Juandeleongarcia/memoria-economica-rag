# Fase 15 — decisión y resultados reales

Base: `4bf4749`. Fecha: 16/12/2026. **No se activa la candidata completa. La aplicación conserva la configuración estable de fase 14.** No se afirma que sus limitaciones históricas estén resueltas.

## Comparación completa de la aplicación

Doce generaciones nuevas, seis por configuración, todas mediante `/api/preguntas` con conversación nueva. Contextos recuperados automáticamente por la misma federación E5 Small/FAISS/FTS5. Sin selección manual, acceso a las sesenta finales ni cambios de preguntas después de observar las respuestas. Cada solicitud se reserva antes del POST; sus respuestas, borradores y pasajes se conservan. Véanse [diseño](diseno.json), [diagnóstico y enmienda](diagnostico.md), [juicios humanos](juicios.json) y [respuestas íntegras con fuentes](respuestas_completas.md).

| Pregunta | Activa | Candidata | HTTP antes / después |
|---|---|---|---:|
| Q1. FMI y Banco Mundial | Correcta | Correcta | 41,76 / 42,34 s |
| Q2. New Deal comercial y GATT | Incorrecta | Parcial | 42,30 / 62,72 s |
| Q3. Préstamos, reparaciones y deudas | Incorrecta | Correcta | 37,85 / 64,47 s |
| Q4. Reformas de la ocupación de Japón | Correcta | Correcta | 32,58 / 39,89 s |
| Q5. Efectos del embargo de 1973 | Parcial | Incorrecta | 33,38 / 449,95 s |
| Q6. PIB España/Francia 2020 y pandemia | Parcial | Parcial | 33,33 / 51,75 s |

Control: **2/6 correctas (33,3 %), 2/6 parciales y 2/6 incorrectas**. Candidata: **3/6 correctas (50 %), 2/6 parciales y 1/6 incorrecta**. Ninguna abstención completa ni error técnico HTTP; ambas configuraciones responden siempre, lo que no garantiza respaldo suficiente. El estado automático `parcial` de la API no es la calificación humana. No se contabilizan parciales como correctas.

Media HTTP: **36,87 s** activa y **118,52 s** candidata, incluyendo el pico de Q5. Ollama atribuye 434,10 s de Q5 a decodificación y 15,35 s al procesamiento del prompt; la causa del pico no está establecida. No se elimina ese dato de los agregados ni se repite la consulta. Sin Q5, solo como dato descriptivo adicional, la candidata promedia 52,23 s. Consumo: activa 5276 tokens de entrada +1113 de salida; candidata 6297+1811. Ambas usan únicamente recursos locales.

## Qué mejora y por qué no basta

- Q3 preserva finalmente el circuito bancos estadounidenses → Alemania → reparaciones a Francia y Reino Unido → deudas a Estados Unidos, que el control explicaba bien en una idea y contradecía en otra. La candidata evita esa inversión y la fecha de comisión indebidamente asignada.
- Q2 elimina la ejecución inventada de acuerdos RTAA por el banco de exportación, desarrolla la continuidad del procedimiento negociador y no corta palabras a los 350 caracteres. Sigue confundiendo la sigla de la ITO con «OIT» sin desarrollarla: se considera parcial por precisión institucional insuficiente.
- Q1 sigue siendo correcta con dos ideas; Q4 usa tres sin perder los objetivos. No hay motivo para forzar seis posiciones en todas las respuestas. Q4 añade redundancia y no demuestra mejora sustantiva.
- Q5 introduce una generalización material del sujeto: la fuente dice «Arab members of OPEC» y la respuesta publicada atribuye inicialmente el embargo a la OPEP en conjunto. La frase siguiente sobre miembros árabes y extensión del embargo no corrige explícitamente la atribución inicial. No se acepta esa regresión aunque baje el total de respuestas incorrectas en la muestra.
- Q6 mantiene intactas las cifras WDI y la diferencia de 3,50 puntos porcentuales, pero amplía contenido sobre América Latina ajeno a la comparación y reproduce una previsión de 2020 sin encuadre retrospectivo. Más texto no resuelve la recuperación deficiente del mecanismo pandémico.

## Diagnóstico preciso

El límite de dos ideas no es el único cuello de botella. La candidata utiliza dos, seis, seis, tres, seis y tres ideas originales, respectivamente. Algunos fallos son de interpretación: sujetos colectivos, denominación institucional y encuadre temporal. Las anclas oracionales ayudan a conservar relaciones, pero no garantizan la fidelidad semántica. No se añade otro verificador generativo.

El límite de 350 caracteres del contrato activo puede cortar palabras aun cuando Ollama devuelva `stop`; esto se observa directamente en Q2. La candidata lo eleva a 1400 y permite seis ideas, con 1024 tokens como techo de salida. No hay evidencia aislada suficiente para activar solo una parte de ese paquete y afirmar que conservará sus ventajas sin las regresiones: el experimento compara configuraciones completas, no un factorial de componentes.

Hay descartes de distinta naturaleza. En Q3 candidata, una propuesta se redacta como hecho consumado y se rechaza justificadamente. La mención de dólares falla porque el ancla solo contiene `$`; la procedencia monetaria es insuficiente para el control literal acotado. En Q5 candidata, inflación/estancamiento aparecen en el pasaje elegido, pero su fecha añadida solo figura en el título y la pregunta; el filtro numérico rechaza por no estar dentro de esa oración. Es un rechazo temporal demasiado estricto en ese caso, aunque el borrador también simplifica la explicación multifactorial. No se relajan globalmente los controles numéricos para solucionar un ejemplo concreto.

## Configuración que queda activa

Se restaura **byte a byte** `config/contexto_local.json` desde `config/contexto_local_respaldo_fase14.json`. Sin síntesis adaptativa ni registro permanente de prompts. Misma federación, 184 versiones autorizadas, cuatro fragmentos, presupuesto de 900 tokens E5 para recuperar y 3600 caracteres para conservar contexto; Qwen 3.5 4B, dos ideas, 384 tokens máximos de salida, contexto 4096 y razonamiento desactivado. No se cambian permisos, índices, cálculos, fuentes ni frontend.

El candidato y su trazado opcional quedan separados mediante configuración para poder interpretar los resultados conservados; no constituyen una nueva arquitectura activa. La versión completa previa sigue recuperable en Git `4bf4749`. Copias de configuración en `config/*_respaldo_fase14.json`. No se seleccionan rutas por pregunta para ocultar fallos de evaluación.

Regenerar únicamente el informe, sin búsquedas ni inferencia:

```powershell
.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase15.py
```

**El presupuesto de doce generaciones está agotado.** No borrar `outputs/fase15/reservas_http.json` ni repetir consultas completadas. La siguiente decisión requerirá autorización de otra fase; este cierre no inicia nuevas líneas de trabajo.


## Comprobaciones de cierre

- **289 pruebas Python correctas** en la ejecución completa final (25,74 s). Cubren contratos, fuentes, revocación de permisos, referencias inexistentes, cálculos, almacenamiento y backend. El primer intento se interrumpió por falta de progreso; se hizo independiente de la configuración activa un test del contrato estable que usa transporte simulado. No se repiten generaciones reales. La única traza sintética se separa de las doce trazas de evaluación.
- Inicio, salud, preparación y `/api/openapi.json`: **HTTP 200**. La ruta `/openapi.json` devuelve 404 porque el esquema está configurado bajo `/api`; no se modifica esa configuración. Motor preparado con síntesis adaptativa y trazado desactivados. [Comprobación HTTP](http.json).
- Los dos FAISS conservan sus SHA-256. Los doce resultados terminan con `stop`; el máximo de entrada+salida es 1602 tokens frente al contexto de 4096. Esto descarta un agotamiento observado de tokens, pero no el corte de cadenas a 350 caracteres detectado en el contrato del control. [Integridad y comparación](cierre.json).
- Cero cambios en frontend, almacenamiento, consultas o fórmulas económicas. No se repiten pruebas JavaScript porque el frontend no se modifica. Los ensayos de embeddings de unittest usan datos y motores simulados en carpetas temporales: no reconstruyen los índices del corpus.
- Auditoría segura de candidatos: sin coincidencias con credenciales conocidas ni patrones habituales; `.env`, posibles copias, pesos, datos y trazas privadas excluidos. La comprobación no garantiza detectar cualquier secreto desconocido. [Seguridad](seguridad.json).
- Las cuatro eliminaciones antiguas quedan sin preparar ni incluir en el commit; no se modifica `enunciado`. No se descarga contenido ni se utiliza Groq.
