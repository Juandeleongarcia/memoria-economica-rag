# Fase 7 — punto de control previo a las generaciones

Base e0ae7c2. Fecha 15 de diciembre de 2026. La versión estable se conserva.
No se ejecuta el banco final ni se modifica el frontend o el cálculo cuantitativo.

Hipótesis 1: ampliar candidatos por facetas/traducciones económicas de búsqueda,
puntuar unidades explicativas completas y conservar aportes complementarios.
No se cambian vectores, corpus ni permisos y no se usan evidencias manuales.

Hipótesis 2: comparar Qwen 3.5 4B y Qwen2.5 7B Instruct Q4_K_M con idénticos
contextos recuperados automáticamente, prompt, semilla y parámetros. Solo cambia
el generador; salida natural con hasta cuatro aportes vinculados a extractos reales.
La referencia desconocida no se reinterpreta ni se reasigna.

Alternativa única descargada: `qwen2.5:7b-instruct-q4_K_M`, 4,7 GB según
https://ollama.com/library/qwen2.5:7b-instruct-q4_K_M . Apache 2.0 y español,
confirmados también en https://huggingface.co/Qwen/Qwen2.5-7B-Instruct .
Estimaciones previas: 5–7 GB de RAM de inferencia y 30–100 s por respuesta;
no son mediciones. Se descarga por su perfil instruct/multilingüe y para comprobar
los fallos de fidelidad de fase 6, sin presumir superioridad por parámetros.
No se cargan dos generadores a la vez. Qwen 3.5 se conserva en disco como respaldo
manual, sin fallback automático. No hay API externa en las consultas.

Protocolo previo: tres preguntas piloto (depresión, Bretton Woods, petróleo),
dos modelos = seis chats. Solo si hay mejora clara se congela candidato y se hace
una validación de seis preguntas más, incluidas dos ajenas al diseño de esta fase.
Máximo doce chats iniciales en total; reserva persistente antes de cada solicitud,
sin reintentos de preguntas completadas/reservadas. Salidas y contextos privados:
`outputs/fase7`. Las evaluaciones anteriores no se sobrescriben.

Diagnóstico existente: hay soporte autorizado en el corpus para las seis preguntas
de fase 6. Fallan selección, pérdida de antecedentes, mezcla de citas, interpretación
de relaciones y cautelas; hay además un falso rechazo de porcentajes equivalentes.
No se justifica una adquisición masiva ni reconstruir embeddings para esos problemas.

## Segundo checkpoint

Completadas seis inferencias pareadas sobre contextos automáticos idénticos.
Qwen2.5 tarda 105,79/85,49/86,77 s, omite medidas recibidas y mezcla datos bajo
referencias erróneas. No justifica su adopción. Qwen 3.5 tarda 59,20/70,97/64,50 s;
mejora algunos aportes pero sigue mezclando fuentes. Los resultados se conservan
en `outputs/fase7/resultados`, sin reescribirlos con posteriores correcciones.

Se localiza una pérdida en el recorte de candidatos: ventanas largas o selección
léxica previa ocultan el desenlace/medidas. Se conservan ventanas cortas y largas,
se puntúan documentos y pasajes y se recupera una faceta de medidas independiente.
Los contextos posteriores se guardan aparte (`mapeo_r3`); no se presentan como el
mismo experimento de modelos ni se eligen extractos manualmente.

Última hipótesis del bloque inicial: sintetizar por separado hasta tres extractos
con Qwen 3.5. Cada inferencia recibe solo uno; el código fija su procedencia antes
de llamar y rechaza etiquetas/URLs generadas. Composición determinista, sin segunda
síntesis que mezcle fuentes. Dos preguntas × tres llamadas = seis llamadas restantes.
Solo si mejoran realmente se congela la versión y se valida con tres consultas
adicionales (comparación y dos fuera del diseño), máximo nueve llamadas en el bloque
reducido posterior. Aún no se activa la alternativa en la aplicación.

Se añade equivalencia numérica de representación, sin cambiar % por puntos
porcentuales ni ignorar signos. No se alteran cálculos SQL/Decimal. Pruebas nuevas
verifican además aislamiento de extractos y ausencia de reasignación de citas.
