# Fase 6 — cerrada sin adoptar el candidato

Base: `1f93636`. Fecha: 15 de diciembre de 2026. Se conserva el motor estable;
el candidato `MotorSimple` aún no se usa en la aplicación.

Protocolo previo: seis preguntas; S1 Bretton Woods, S2 petróleo 1973/1979,
S3 Gran Depresión, S4 desempleo español 2008 y dos preguntas del banco de
desarrollo fuera del ajuste de esta fase (Q0031 y Q0021). No se abre el banco final.
Tope global: doce chats reales. S1 y S2 comparan A actual, B natural, C manual JSON
y C manual natural; las otras cuatro solo B. No son seis tríadas pareadas.

Los cuatro diagnósticos C ya están guardados en `outputs/fase6/resultados`:
Bretton Woods JSON omite el cierre de 1971 pese a recibirlo; natural sí lo recoge.
Petróleo presenta tanto simplificación del modelo (pierde el «hasta entonces»
del informe de 1979) como rechazo determinista de formatos numéricos equivalentes
(`20-50%` frente a `20 and 50 per cent`) y causalidad categórica. No se repiten.

`scripts/experimento_fase6.py` conserva solicitud, contexto canónico, salida original,
TTFT, tokens y resultado validado antes de avanzar. Reserva cada llamada previamente
en un contador global y no reintenta intentos reservados ni resultados existentes.
Los extractos manuales solo los lee el script del brazo C, nunca el motor.
Se mantienen permisos individuales, cuotas persistentes, literalidad y validadores.

Completado: 32 selecciones locales de contexto sin LLM, configuración única B
congelada, doce chats guardados, revisión puntual del corpus y valoración asistida.
B no mejora: 2 parciales, 3 incorrectas y 1 abstención injustificada. A conserva
dos parciales en los dos casos pareados. C aporta un acierto acotado, dos parciales
y otra abstención injustificada. No se repiten intentos ni se extrapola a todo el banco.

244 pruebas Python y 10 de frontend correctas. Aplicación estable preparada en
localhost:8000; `ServicioRAG` sigue utilizando `MotorLocal`, no `MotorSimple`.
Sin adquisiciones, cambios de modelo, embeddings nuevos, modificaciones cuantitativas
o del frontend. Las cuatro eliminaciones antiguas quedan fuera de los commits.
Checkpoint inicial seguro `ead29e6` sincronizado; véanse informe y respuestas completas.

Pendiente para una fase futura autorizada: fidelidad semántica y citas, selección de
alcance/antecedentes, falsos negativos numéricos y eventual estudio de otro modelo.
No se declara resuelta la calidad histórica. `outputs/fase6` conserva todos los
checkpoints y prompts privados; no borrarlo si se desea reanudar sin duplicaciones.
