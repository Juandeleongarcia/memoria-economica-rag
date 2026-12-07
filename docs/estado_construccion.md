# Construcción económica y documental: registro de continuidad

Inicio: 05/12/2026, desde `a515b26`. Corpus conservado: 443 recursos descargados.

## Alcance autorizado

SQLite persistente, lectores tabulares, normalización conservadora, documentos y
fragmentos con trazabilidad, consultas deterministas y actualización incremental.
Sin nuevas fuentes económicas, embeddings, FAISS, orquestación RAG ni frontend.
Los datos simulados del ZIP docente quedan fuera de la ingesta.

## Bloques de trabajo y aceptación

1. **Fundamentos y esquema:** conservar el esquema previo, ampliarlo mediante una
   migración y validar identidades, claves, revisiones y estados de procesamiento.
2. **Datos económicos:** cargar todos los perfiles locales útiles por lotes, con
   Decimal, unidades y códigos originales; poner en cuarentena lo no verificable.
3. **Documentos:** reutilizar OCR revisado, conservar páginas y limpiar ruido;
   generar fragmentos medidos con el tokenizador E5, sin inferencia del modelo.
4. **Consulta y cálculo:** API Python parametrizada, selección explícita de fuentes,
   compatibilidad y referencias de cada operación; sin SQL libre generado por LLM.
5. **Validación y cierre:** integridad, contraste contra originales, segunda ejecución
   idempotente, cambios/eliminaciones/reanudación, métricas calculadas y GitHub.

## Decisiones iniciales

- Valor decimal como texto y aritmética Decimal; no CAST REAL para cálculos exactos.
- Códigos, unidades o estados ambiguos quedan marcados, sin equivalencias inventadas.
- Ediciones separadas y activación solo al completar el recurso. Checkpoint durable
  por lote; una interrupción conserva el estado anterior válido.
- Fuente de verdad SQLite; cambios documentales alimentan una cola para FAISS futuro.
- Tokenizador local fijado por revisión/hash; solo vocabulario, sin pesos ni embeddings.
- Los archivos originales y la base derivada permanecen privados y fuera de Git.

## Estado

Releídos el PDF oficial de cuatro páginas, la metodología y el código/README/datos
del ejemplo, directamente de los materiales intactos. Se mantienen los requisitos
de referencias, cálculos reproducibles, único LLM y abstención; los 75/15 términos
del ejemplo son una recomendación, no una obligación de chunking.

Primer checkpoint: `90c239b`, sincronizado con GitHub. Esquema versión 2 y lectores
económicos implementados; carga completa en curso, aún sin afirmar cobertura final.
Las primeras cargas reales de MPD/BM y las pruebas de edición/reanudación pasan
integridad y claves foráneas. Regresión ampliada a 47 pruebas locales superadas.

Segundo bloque: extracción documental con caché por página, OCR reutilizado,
fragmentador E5 por tokens reales y consultas/cálculos parametrizados implementados.
Pendiente ejecutar el corpus completo, contrastar muestras, medir y cerrar informes.

Incidencia del entorno de pruebas: Windows denegaba escrituras bajo el temporal
del sandbox. Ejecutar unittest con TMP/TEMP dentro de `.cache` resuelve el problema;
no requirió instalar paquetes ni alterar la integración de Groq.

Tercer bloque: 48 pruebas locales superadas; prueba documental real aislada con
594 páginas y 1.698 fragmentos (cuatro recursos, no corpus completo). Se añadieron
controles de reactivación/revocación de fuentes, líneas para HTML/TXT, datos
editoriales explícitos, metadatos compartidos e índices ajustados. El vocabulario
del tokenizador continúa siendo el único artefacto de E5 descargado.

Carga principal en curso: BoE 1.259.942 observaciones y GMD 1.163.694. Son cifras
medidas por recurso, todavía no el cierre global. La caché de páginas llegó al
último PDF; la preparación de fragmentos se ejecuta en paralelo con datos, sin
segundo escritor SQLite. El motor reanuda los lotes confirmados después de los
ajustes del lector. La activación de ediciones es atómica.

## Reanudación del 07/12/2026

No quedaban procesos Python activos. Se recuperaron 6.549.123 observaciones
almacenadas; WID España estaba en el cursor 380.000, con su edición inactiva.
No había ediciones incompletas activas. La carga completa reanuda esa entrada y
reutiliza las cachés, sin repetir fuentes ya terminadas.

Ya incorporados a la base principal: los 242 documentos, 78.411 fragmentos y la
edición corregida de MPD (39.650 observaciones). Sigue la carga restante de WID.
Pasan 51 pruebas locales. Se añade auditoría exhaustiva de tokens/hashes y una
repetición real instrumentada para comprobar IDs y ausencia de escrituras de
evidencia. Los resultados globales definitivos todavía están pendientes.
