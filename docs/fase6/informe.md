# Fase 6 — el RAG simplificado no sustituye al estable

15 de diciembre de 2026. Base `1f93636`. Se completan **doce generaciones locales**
con E5 Small, el índice existente y Qwen 3.5 4B. El candidato queda disponible para
experimentos, **inactivo en la aplicación**. No mejora la calidad en los dos casos
pareados y falla en las dos preguntas de desarrollo fuera del ajuste.

Las [doce respuestas completas, incluido el bruto rechazado](respuestas_completas.md)
y los [resultados medidos](resultados.json) forman parte de esta entrega. No se
presentan estados `parcial` del motor como aciertos semánticos.

## Comparación y alcance

A: motor estable y su JSON nativo, máximo dos afirmaciones/40 palabras, 256 tokens
de salida. B: pregunta → E5 → FAISS/FTS5 → RRF directo → selección de unidades
literales → Qwen con citas numéricas → validadores existentes. C: Qwen con dos
extractos manuales correctos, exclusivamente diagnóstico, sin indexarlos ni leerlos
desde producción. C JSON y natural comparten evidencias, instrucciones, 75 palabras,
dos párrafos y límite 320 tokens; solo cambia el formato. B usa ese mismo cliente.

S1/S2 tienen A, B y C en ambos formatos (ocho generaciones). S3/S4 y H1/H2 solo B
(cuatro). **No son seis tríadas ni una evaluación final independiente.** H1/Q0031
y H2/Q0021 pertenecen al banco de desarrollo y quedan fuera del ajuste de esta
fase, pero pueden haber aparecido en fases anteriores. No se abre el banco final.

Valoración asistida contrastada con el contexto original; una observación por celda.
«Parcial» puede contener errores y exige leer el diagnóstico. Abstención injustificada
significa que el corpus sí permite alguna respuesta, no que debiera aprobarse un
borrador con referencias erróneas.

| Pregunta | A actual | B simplificado | C JSON | C natural |
|---|---|---|---|---|
| Bretton Woods | Parcial | Abstención injustificada | Parcial | Correcta en el alcance revisado |
| Petróleo 1973/1979 | Parcial | Parcial | Parcial | Abstención injustificada |
| Gran Depresión: factores y políticas | No ejecutada | Incorrecta | No ejecutada | No ejecutada |
| Crisis 2008 y desempleo español | No ejecutada | Parcial con error en el relato | No ejecutada | No ejecutada |
| Vulnerabilidades de Asia 1997 | No ejecutada | Incorrecta | No ejecutada | No ejecutada |
| Cooperación europea de pagos y recuperación | No ejecutada | Incorrecta | No ejecutada | No ejecutada |

B: 0/6 correctas, 2/6 parciales, 3/6 incorrectas y 1/6 abstención injustificada.
A: dos parciales en dos casos; no se extrapola a seis. C: una correcta, dos parciales
y una abstención injustificada en cuatro ensayos de solo dos preguntas.

## Dónde falla cada caso

| Caso | Corpus autorizado y pertinencia | Recuperación y prompt B | Generación y validación |
|---|---|---|---|
| S1 | BdE, *Crisis cambiarias*, pp.61–62: diseño y cierre de 1971 suficientes para una explicación breve | Ambos pasajes llegan, acompañados de episodios españoles | Qwen cita 1944 bajo otro extracto y 1971 bajo otro que no contiene esa fecha. El bloqueo es correcto; C natural sí responde, C JSON omite 1971 pese a recibirlo |
| S2 | BIS 1979 p.183 y 1982 p.49: efectos macroeconómicos y costes laborales; no agotan causas políticas de ambas crisis | Llegan comparaciones salariales, pero también una comparación con el encarecimiento de 2005 | B atribuye a 1978–1980 un choque de demanda de otro episodio: se rechaza. C pierde «hasta entonces»; el validador además rechaza 20–50 % frente a «20 and 50 per cent» |
| S3 | Office of the Historian, *The Great Depression and U.S. Foreign Policy*; FMI, *Central Banking in Latin America*, p.13; BdE p.59: mecanismos y políticas con alcance regional explícito | Llegan guerra, restablecimiento del patrón oro y respuesta latinoamericana; también una frase de otra crisis | Invierte la relación: atribuye rigidez a suspender el patrón oro, cuando el pasaje habla de restablecerlo. Ese error se publica. El bruto traduce QE como «encajes cuantitativos». El límite de dos afirmaciones deja fuera parte de las políticas |
| S4 | BdE 2008 pp.54 y 145: destrucción sectorial y desempleo; SQLite aporta la serie | El reranker desplaza esos pasajes por antecedentes, contagio internacional e histéresis genérica de 2013 | Se conservan 8,23 %→26,09 % y +17,86 pp, sin cambiar SQL. Qwen convierte una posibilidad de histéresis en efecto observado; pasa el control determinista |
| H1 | ADB, *Asian Development Outlook 2015*, p.79: entradas de capital, subdesarrollo financiero y calidad de inversión | El pasaje positivo conocido no llega al prompt; se seleccionan contagios a otras áreas | Se publica «este país» sin identificarlo; no responde a las vulnerabilidades asiáticas. El control de cifras/anclas no basta |
| H2 | BIS 1950 p.183: reservas escasas, crédito, compensación y comercio intraeuropeo | No llega el mecanismo de posguerra; aparecen Pactos de la Moncloa y coordinación monetaria posterior | Une cooperación europea y superávits españoles de 1978–1979 sin respaldo. Las citas son reales, pero no prueban esa relación |

La revisión puntual posterior a la congelación confirma permisos locales vigentes
y unidades narrativas con cuota disponible en esos documentos. Los qrels son
positivos conocidos, no exhaustivos. En H1/H2 se conserva el contexto final y el
prompt, pero no el ranking completo intermedio; no se atribuye sin prueba la pérdida
exacta a FAISS, FTS o al reranker. No se reejecuta para fabricar ese diagnóstico.

El corpus contiene textos explicativos reutilizables, no solo estadísticas: historia
monetaria, reconstrucción europea, depresión y respuesta regional, vulnerabilidad
asiática y mercado laboral español. Esta revisión no certifica cobertura universal.
**No se adquieren nuevas fuentes:** los errores observados no prueban una ausencia
documental que justifique ampliarlo ahora. Tampoco se fabrican textos con respuestas.

## Contexto, reranking y diversidad

Antes de generar B se comparan, sin LLM, 1.400 y 2.400 caracteres × reranking sí/no
× diversidad suave sí/no, en S1–S4: 32 selecciones sobre cuatro recuperaciones,
64/64/64/59 unidades candidatas. Unidades literales de hasta 900 caracteres;
máximo cuatro, cuotas por obra y un ID canónico por fragmento. No se cambian chunks
ni vectores. La suma real puede quedar por debajo del presupuesto por esos límites.

| Mecanismo | Observación real |
|---|---|
| 1.400 frente a 2.400 caracteres | Con reranking, 1.400 conserva el diseño de Bretton Woods, pero pierde el cierre de 1971; 2.400 permite ambos |
| Reranker local | Aporta diferencias laborales en S2 y causas/políticas en S3; en S4 desplaza evidencia laboral española pertinente. No mejora siempre |
| Diversidad suave | No añade soporte decisivo; puede introducir otro conflicto o una nota bibliográfica. No se activa |

Se congela B con **2.400 caracteres, reranking sí, diversidad no**, antes de generar
sus seis respuestas y sin usar H1/H2 para elegir. No se ajusta después. La comparación
de presupuestos es de evidencia seleccionada, no de respuestas generadas para cada
presupuesto. No se anuncia un ganador universal del reranking ni del tamaño.

## Mediciones

TTFT desde la solicitud a Ollama hasta el primer contenido, no primera cabecera HTTP.
Los totales incluyen recuperación y validación; excluyen la precarga vacía previa.
A se instrumenta con streaming conservando su prompt, esquema y parámetros.

| Intento | TTFT (s) | Total (s) | Tokens entrada/salida |
|---|---:|---:|---:|
| A S1 JSON | 10,16 | 68,57 | 580/84 |
| A S2 JSON | 7,85 | 22,93 | 564/88 |
| B S1 natural | 12,08 | 69,48 | 717/122 |
| B S2 natural | 13,70 | 35,02 | 899/116 |
| B S3 natural | 11,22 | 34,72 | 752/150 |
| B S4 natural | 11,89 | 26,39 | 784/69 |
| B H1 natural | 12,16 | 29,77 | 818/82 |
| B H2 natural | 13,72 | 30,69 | 873/79 |
| C S1 JSON | 10,38 | 25,55 | 449/122 |
| C S1 natural | 6,89 | 14,49 | 456/65 |
| C S2 JSON | 7,24 | 22,92 | 464/129 |
| C S2 natural | 7,30 | 20,59 | 471/112 |

Total registrado: **7.827 tokens de entrada y 1.218 de salida**. RSS Python máximo
observado al terminar inferencias: A 2,54 GiB; B 2,35 GiB; C 0,38 GiB, que no carga
E5/FAISS. No incluye Ollama. Instantánea separada: runner de Qwen 2,85 GiB RSS;
memoria de modelo declarada por Ollama 2,93 GiB, VRAM cero; sistema con 0,96 GiB
libres de 13,84 GiB. No son picos globales ni se suman como memoria exclusiva.

Los primeros totales A/B incluyen carga fría de recuperación; los siguientes usan
modelos/cachés calientes. Algunas pruebas locales se solapan con B. Sin repeticiones,
semilla fijada ni aislamiento de carga, estas cifras diagnostican costes, **no son
un benchmark comparativo controlado ni garantía de latencia de demostración**.

## Decisión, seguridad y continuación

Se conserva **MotorLocal estable**, sin integrar B en `ServicioRAG`. La salida natural
funciona mejor que JSON solo en C/Bretton Woods; no resuelve referencias, alcance ni
fidelidad en los demás casos. Qwen omite evidencia suficiente incluso en C JSON y
pierde cautelas en petróleo. Esto justifica estudiar otro modelo local en una fase
posterior, sin cambiarlo ahora; no demuestra que otro modelo vaya a resolverlo todo.

Prioridades pendientes: correspondencia semántica entre proposición y extracto,
alcance/antecedentes de unidades históricas, selección multiaspecto, y normalización
numérica verificable de formatos equivalentes. No se relajan protecciones para
aprobar estas salidas ni se inicia otra optimización.

Cada llamada se reserva antes de enviarla; se guardan prompt, contexto literal,
salida original y resultado por pregunta. Reanudar conserva intentos reservados y
no repite resultados. Los extractos manuales y prompts completos permanecen en
`outputs/fase6`, excluido de Git; el repositorio contiene resultados propios y
referencias, no los originales completos. Permisos se releen por hash, documento
y fuente, se comprueban texto canónico y cuotas persistentes antes de B/C.
La ampliación del campo de cita de 700 a 1.000 caracteres permite validar unidades
literales de 900; no amplía permisos, cuotas ni el tamaño de los pasajes estables.

**244 pruebas Python correctas** (22,132 s) y **10 de frontend**. El primer intento
de la suite quedó bloqueado en el entorno restringido; se detuvo solo ese proceso
y terminó con acceso local para TestClient en Windows. Las pruebas nuevas cubren
revocación, literalidad, versión, cuotas, etiquetas desconocidas y streaming.
No se interpretan como evidencia de calidad histórica.

FAISS conserva su SHA-256 `01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`,
79.537 vectores y 384 dimensiones. No se escriben los datos del corpus ni se generan
embeddings. Frontend, modelo, permisos y lógica cuantitativa mantienen sus archivos.
Sin Groq, servicios externos, nuevas descargas o preguntas finales. Las cuatro
eliminaciones antiguas quedan fuera de los commits.

Reproducción con el Python de `.venv`: `scripts/preparar_fase6.py`,
`scripts/experimento_fase6.py C`, `... ablacion`, `... congelar`, `... B`, `... A`,
`scripts/diagnosticar_corpus_fase6.py` y `scripts/resumir_fase6.py`. Con los checkpoints
existentes no se repiten generaciones; no borres `outputs/fase6/llamadas.json`.
Los extractos diagnósticos y resultados privados no se recuperan al clonar GitHub:
deben conservarse localmente. La aplicación se abre con `iniciar_app.bat`.
