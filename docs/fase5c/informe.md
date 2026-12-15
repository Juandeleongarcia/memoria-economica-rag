# Fase 5C — cierre con objetivo histórico pendiente

15/12/2026. Base: 8a388fc; checkpoint recuperable a6e4e0a.
**No se ha demostrado una mejora histórica global suficiente ni el objetivo de
10–20 segundos.** Se retienen correcciones verificables de selección, referencias,
fechas e interpretación; se retira el ensayo de generación más larga. El generador
activo vuelve a sus dos afirmaciones/40 palabras, con IDs restringidos y validación
adicional. La configuración activa final no se vuelve a inferir: el límite de ocho
ya se ha consumido. No se declara preparada para la defensa por estas pruebas.

## Correcciones conservadas

- La diversidad deja de ser un veto al tercer fragmento de una misma obra. Se
  ponderan relevancia, cobertura y redundancia; no se exige variedad institucional
  a costa del contenido. Una regresión comprueba el caso de tres pasajes relevantes.
- Las comparaciones separan dos acontecimientos, con hasta cuatro búsquedas, y
  reservan evidencia de ambos durante la compactación. Se eliminan consultas que
  solo difieren en puntuación. El contexto sigue limitado: tres extractos,
  excepcionalmente cuatro para dos acontecimientos; permisos por obra intactos.
- Ventanas y citas permanecen literales, con offsets. Se conservan antecedentes,
  pero no se funden en una misma unidad dos oraciones de años distintos. Se filtran
  recomendaciones sobre una «crisis presente» cuando se pregunta por otra histórica.
- Guardias contra monedas/países trasladados de una oración fechada a otra, fechas
  añadidas, recomendaciones presentadas como hechos y deícticos sin anclaje. Los
  años abreviados como 1973–74 se normalizan sin inventar años intermedios.
- El JSON Schema enumera los únicos IDs de pasaje posibles. Si el servidor incumple
  el enum, se descarta la afirmación con ID inexistente; no se reasigna a otra fuente
  ni se pierden las demás afirmaciones válidas. Este cambio se prueba con transporte
  simulado, sin un noveno intento real. Una cita existente no garantiza por sí sola
  que respalde la afirmación: esa limitación permanece.

El reranking enriquecido se descartó: mediana de 8,61 s en las trece consultas
anotadas frente a 2,80 s antes, sin mejora en las anclas. Se conserva el reranker
con consulta original y hasta 64 candidatos. Con selección corregida se midieron
2,05 s de mediana, con cachés; no es una comparación fría de velocidad.

## Resultados de ocho generaciones reales

Los dos primeros casos son pilotos v1; los seis restantes, v2. Ambos ensayos de
generación ampliada quedan descartados. «Parcial» es el estado operativo original,
no una calificación de exactitud. Las referencias anteriores se reutilizan sin
volver a generar; algunas proceden de otras configuraciones y no permiten atribuir
causalmente una diferencia de latencia a un cambio concreto.

| Consulta | Referencia anterior | Ensayo 5C | Evaluación asistida |
|---|---:|---:|---|
| Gran Depresión y políticas | 26,02 s; parcial | 48,67 s; parcial | Recomendación posterior mal situada; la revalidación la elimina. No cubre suficientemente las políticas adoptadas. |
| Bretton Woods | 27,25 s; parcial | 41,76 s; parcial | Mezcla de hechos de 1967/1971; una afirmación se rechaza al revalidar. |
| 1929 frente a 2008 | 59,89 s; abstención experimental 5A | 36,94 s; abstención | Vinculación incorrecta de afirmaciones/cifras a citas y traducción errónea de quantitative easing. Los controles no publican esas afirmaciones. |
| Petróleo 1973/1979 | 33,58 s; abstención | 44,08 s; error técnico | Referencia de pasaje inexistente; no hay respuesta económica publicada. |
| Integración regional e industria africana | 16,47 s; abstención | 25,02 s; error técnico | Sí llegan extractos pertinentes sobre inversión, integración y capacidad productiva; falla la referencia generada. |
| Crisis de 2008 y desempleo español | 20,58 s; parcial | 47,43 s; parcial | Cifras deterministas conservadas; una propuesta se presentó como aplicada y se elimina al revalidar. La explicación directa del empleo sigue incompleta. |
| Japón de entreguerras, fuera del ajuste | Sin medición previa comparable | 21,75 s; error técnico | Referencia inexistente; respuesta económica no evaluable. |
| Competencia tras entrar España en la CEE, fuera del ajuste | 30,84 s; parcial | 35,83 s; parcial | Mezcla contexto anterior/posterior a la adhesión. El validador automático no detecta todo el problema de alcance. |

Tres fallos técnicos, una abstención y cuatro respuestas operativamente parciales:
no son ocho respuestas correctas. Los registros originales no se sobrescriben.
La revalidación posterior es determinista: elimina la recomendación de otra crisis,
la mezcla de fechas/monedas y la propuesta convertida en medida aplicada; **no es
una nueva generación ni una nueva medición de latencia**.

Respuestas completas originales, revalidaciones y fuentes:
`outputs/fase5c/respuestas_completas.md`. Extractos, PIDs y borradores se conservan
en las carpetas privadas v1/v2. `resultados.json` publica solo metadatos técnicos,
juicios y referencias bibliográficas. No se publican documentos restringidos.

## Recuperación, velocidad y límites

22 consultas de recuperación sin generación: nueve prioritarias y trece con
anotaciones anteriores. Doce de estas últimas tenían un fragmento positivo exacto
anotado: 2/12 llegan al ranking16 y 1/12 al contexto, tanto antes como en el ensayo
de selección. **No se ha demostrado mejora de esa métrica.** Hay pasajes alternativos
pertinentes inspeccionados —por ejemplo, comercio e inversión en China en BIS 1992,
e inversión/integración africana en UNCTAD 2010—, pero no se contabilizan como un
salto de recall sin un gold completo e independiente. Las dos consultas reservadas
de desarrollo solo se ejecutan en generación; no se utiliza el banco final.

De cinco respuestas con métricas completas: 3.215 tokens de entrada y 1.239 de
salida. Faltan los contadores de tres errores de referencia del ensayo: no se
presentan como cero ni se estiman. Aproximadamente el 73 % del tiempo conjunto de
esas cinco consultas corresponde a decodificación; 26–36 s solo para generar.
La recuperación de unos segundos no es ya el único cuello de botella. Precarga,
embedding, FAISS, FTS5, reranking, selección, prompt, generación y validación están
desglosados en los registros privados. Esos tiempos no se atribuyen al generador
breve restaurado, que no se vuelve a evaluar realmente en esta fase.

Primera Guerra Mundial, China y franquismo se revisan a nivel de recuperación;
no se generan nuevas respuestas sobre ellos para respetar el presupuesto. La
insuficiencia del contexto seleccionado no demuestra un vacío del corpus. No se
ha confirmado una carencia documental que justifique descargar fuentes nuevas.

## Interpretación y preservación

La consulta del PIB real español durante pandemia/recuperación deja de requerir
un intervalo o código técnico: ventana explícita 2019–2023 y única serie anual
Eurostat de volumen encadenado 2020, en euros, cuando existe sin ambigüedad. Prueba
real: suficiente en 0,064 s, cero llamadas LLM. No se altera el cálculo cuantitativo.

Mundo/Europa/Asia: se muestra la evolución disponible del mundo en 0,054 s y se
declara qué parte de la comparación no puede resolverse sin composición regional.
No se sustituyen continentes por UE, zona euro ni regiones del Banco Mundial.
Es una respuesta parcial, no una comparación mundial/europea/asiática completa.

Se mantienen E5 Small, Qwen 3.5 4B, los originales, SQLite, permisos y el índice
previo. No se instalan dependencias ni se reconstruyen vectores. No hay Groq,
fuentes externas durante consultas, cambios estéticos ni preguntas finales.
Las cuatro eliminaciones antiguas quedan fuera de los commits.

Reanudación de registros existentes, con guardia global de ocho intentos:

```powershell
.\.venv\Scripts\python.exe -X utf8 -B scripts/evaluar_fase5c.py --fase generar --revision cierre
.\.venv\Scripts\python.exe -X utf8 -B scripts/cerrar_fase5c.py
```

El primer comando no ejecuta nuevas generaciones: todos los IDs ya tienen intento.
El segundo consolida resultados y reutiliza pruebas numéricas guardadas. Si cambia
el código de una revisión congelada, se bloquea mezclar resultados. No borre los
checkpoints para forzar repeticiones.

## Comprobaciones finales

131 pruebas dirigidas correctas en 4,392 s: recuperación, referencias, permisos,
interpretación, historial y cálculos. Hash del índice intacto; ninguna diferencia
en frontend, modelo E5, permisos ni módulos de aritmética/análisis descriptivo
respecto de 8a388fc. La guardia de reanudación se ejecutó y no hizo llamadas nuevas.
Aplicación preparada en http://localhost:8000; interfaz, salud y OpenAPI HTTP 200.
La comprobación de arranque no incluye preguntas generativas adicionales.
