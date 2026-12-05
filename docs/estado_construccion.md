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

Implementación y resultados por registrar en los siguientes puntos de control.
