# Fase 16 — mejoras activas y decisión práctica

Base `de0cf4f`. Cierre: 16/12/2026. **Se activan los arreglos técnicos y de siglas. Se mantiene la síntesis conservadora; la candidata adaptativa no supera los controles.**

## Qué cambia en el producto

- Se elimina el maxLength de cadena del esquema enviado al decodificador. El techo local de seguridad es 1400 caracteres por afirmación: un exceso se rechaza íntegro, sin recortar palabras. Un control real devuelve una afirmación de más de 350 caracteres completa. Se permiten hasta 1024 tokens de salida, sin mínimo de longitud. El perfil conservador mantiene dos afirmaciones, que pueden ser párrafos desarrollados; la variante de hasta seis no se activa.

- Plazo nominal de 90 segundos para la inferencia HTTP completa, con cancelación y sin reintentos. Se rechazan salidas truncadas o recibidas fuera de plazo. El error no publica una respuesta incompleta como válida. La cancelación de nuestra conexión no certifica el cese instantáneo de todo trabajo interno de Ollama.

- Petición temporal de sistema y pantalla activos durante la generación en Windows, con restauración del estado anterior incluso ante error. No cambia el plan energético ni deja la pantalla siempre encendida al terminar. Mantiene el modelo residente con keep_alive=-1. Windows puede imponer suspensión, especialmente en batería; no se garantiza retorno en tiempo real mientras el proceso está suspendido.

- En consultas mixtas, un fallo del LLM conserva el texto numérico válido y añade el error documental explícito, manteniendo estado error_tecnico. Corrige la pérdida de cálculos observada en N6, sin cambiar SQL, fórmulas ni reclasificar aquel resultado HTTP.

- El validador reconoce WWI/WWII/WW1/WW2 como denominaciones de sus respectivos conflictos, sin confundirlos ni modificar la recuperación. Se comprueba sobre 23 borradores guardados: recupera una afirmación respaldada y no elimina ninguna previamente aceptada. No se añade otro verificador ni reglas para planes o acontecimientos de las preguntas.

## Evaluación real

Doce solicitudes nuevas al modelo por el recorrido HTTP real: once salidas recibidas y un agotamiento de plazo. Conversaciones independientes, recuperación automática y mismos fragmentos en cada pareja. Sin contextos manuales ni preguntas finales. La API respondió 200 en los doce casos; un 200 con estado error_tecnico no se cuenta como respuesta correcta. Las clasificaciones corresponden al texto realmente publicado, no al número de citas ni al estado parcial automático de la API.

| Tema | Conservadora con arreglos | Candidata | Segundos antes / después |

|---|---|---|---:|

| FMI/BIRF | correcta | correcta | 50.29 / 53.37 |

| RTAA y GATT | parcial | parcial | 46.64 / 84.12 |

| Crédito y Plan Dawes | correcta | incorrecta | 46.43 / 50.68 |

| Patrón oro y recuperación | correcta | parcial | 51.76 / 84.20 |

| Embargo petrolero | parcial | parcial | 41.74 / 44.70 |

| PIB Alemania/Francia 2009 y crisis | parcial | error_tecnico | 49.56 / 103.65 |

Control: **3/6 correctas, 3/6 parciales, cero errores graves publicados**. Candidata: **1/6 correcta, 3/6 parciales, 1/6 incorrecta y 1/6 error técnico**. No se suman parciales como correctas. Esta pequeña muestra no estima la fiabilidad ante todas las preguntas desconocidas ni acredita el 80 %. No es comparable numéricamente con fase15 porque se usan nuevas formulaciones.

Medias HTTP: **47,74 s** control y **70,12 s** candidata, incluyendo el error. El objetivo de 10–20 s no se alcanza. Modelo de 4,2B parámetros Q4_K_M en CPU, 3,15 GB asignados por Ollama, size_vram=0. Consumo comunicado: control 5453+1170 tokens; candidata 5922+1422 en sus cinco salidas recibidas. El consumo de la llamada interrumpida es desconocido; el cero de la métrica API no acredita consumo nulo.

Las [doce respuestas completas](respuestas_completas.md) conservan las preguntas, referencias, cálculos, limitaciones, latencias y juicios. [Resultados estructurados](resultados.json), [juicios](juicios.json), [integridad y pruebas](cierre.json). Borradores y pasajes literales se conservan privadamente en outputs/fase16; no se incorporan al corpus ni a Git.

## Por qué se descarta la candidata

La síntesis oracional ayuda a separar afirmaciones, pero pierde antecedentes en unidades como Another loan. En N3 atribuye al Plan Dawes un préstamo del pasaje Young: cita real y cifra real con relación histórica falsa. No se intenta tapar el error con una regla específica. N4 pierde la explicación de recuperación que sí daba el control y el borrador invierte inicialmente el efecto del patrón oro. N5 omite inflación pese a tener seis posiciones y el efecto explícito en la oración seleccionada: no es una falta de espacio. En N6 la candidata no completa la inferencia. Activarla introduciría regresiones de exactitud y utilidad.

La corrección de WWI/WWII se aplica **después** de terminar las doce solicitudes. La revalidación determinista recupera la continuidad RTAA/GATT de N2 candidata; no se reescriben sus respuestas HTTP ni se reclasifica el resultado original como una generación nueva correcta. El código de síntesis candidata permanece desactivado; la corrección del alias sí beneficia al validador general. [Revalidación sin inferencias](revalidacion_alias.json).

## Velocidad y suspensión: evidencia real

El pico de 449,95 s de fase15 coincide con 389,56 s de Modern Standby de Windows (Kernel-Power 506/507, Idle Timeout). Restarlos da 60,38 s, como descomposición retrospectiva y no como nueva medición. Solo hubo una solicitud; carga 0,009 s, prompt 15,35 s y decodificación registrada 434,10 s.

En N6 candidata vuelve a haber suspensión por inactividad y por Austerity Battery Drain Budget Exceeded, aunque estaba registrado el requisito de sistema activo. Se observa retorno HTTP en 103,65 s y error explícito; no se promete que el presupuesto de 90 s pueda responder mientras Windows suspende la aplicación. Tras esa evidencia se refuerza la petición con pantalla activa. Se verifica aceptación nativa y restauración en pruebas, pero **no se repite una generación ni se certifica una nueva prueba larga de batería**. Para la demostración, utilizar alimentación de red. [Eventos y métricas](velocidad.json).

## Comprobaciones y alcance

**297 pruebas Python pasan en la suite completa final (19,19 s)**, incluidos el refuerzo energético y la conservación de cálculos ante error. Detalle en cierre.json. Los intentos de tests bloqueados por el aislamiento de loopback de Windows se detuvieron; las ejecuciones válidas utilizan HTTP simulado. No son llamadas reales al modelo.

Se conservan 184 versiones autorizadas, E5 Small, Qwen 3.5 4B y ambos FAISS con sus hashes. Sin reconstruir embeddings, modificar frontend, consultas cuantitativas, datos económicos ni permisos. Las cuatro eliminaciones antiguas quedan sin preparar. Trazado permanente desactivado. La configuración previa se conserva en config/*_respaldo_fase15.json; la versión completa anterior está recuperable en Git de0cf4f. Restaurar solo configuración mantiene los arreglos de código.

## Límites restantes

Continúan errores de interpretación del LLM pequeño, omisiones incluso con contexto suficiente y recuperación mixta que confunde episodios. El control mixto calcula correctamente, pero omite un mecanismo disponible para Alemania; los cuatro fragmentos no aportan una explicación equivalente para Francia. Las equivalencias patrón oro/patrón cambios-oro y el uso de hoy en denominaciones históricas requieren precisión: no se relajan globalmente por un ejemplo. No se garantiza respaldo semántico solo por tener una cita. Los 90 s son presupuesto nominal de ejecución, no garantía contra suspensión forzada del sistema.

No se abre otra línea de investigación ni se repiten llamadas. El presupuesto de doce intentos está agotado. Para regenerar únicamente el informe: `.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase16.py`.
