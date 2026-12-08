# Revisión individual de permisos — fase completada

Punto de partida: 86be64e, 242 documentos procesados y 23 autorizados para contexto
remoto. Corpus, SQLite y FAISS se conservan. Se revisan avisos individuales y
fuentes oficiales; se separan inferencia remota, cita local y redistribución.

No se amplía autorización por disponibilidad pública, antigüedad o nombre de
institución. Se registran excepciones, límites y situaciones no resueltas. No se
emplean transformaciones para eludir restricciones ni otros modelos generativos.

Registro v2 con 242 decisiones individuales: 106 concesiones para extractos remotos,
104 habilitadas para nuevo contexto y dos informes BIS bloqueados por saldo histórico
no certificable. Otros 33 documentos admiten literal privado local; con los dos BIS,
35 quedan exclusivamente locales operativamente. Los otros 103 permiten solo
bibliografía. Categorías: 12 dominio público Board, 8 CC BY/IGO, 66 reutilización
condicionada, 27 extractos limitados, 97 restricciones expresas y 32 inciertos.

54.939 fragmentos en obras habilitadas, con 43.602 ventanas candidatas Groq;
14.853 fragmentos exclusivamente locales, con 11.776 ventanas candidatas privadas;
6.098 solo referencia; 2.521 excluidos de búsqueda textual. Son candidatos, no
autorización de fragmentos íntegros o envíos ilimitados: se aplican cuotas y filtros.
Cinco fuentes excluidas también en el buscador general, sin reconstruir el índice.

Control previo a SDK implementado: identidad/SHA, original vigente, literalidad,
atribución canónica, extensión conjunta y cuotas acumuladas persistentes para
obras con límite. Revocaciones comprobadas también en caché y reparación.
Tarjetas locales separadas de prompts e historial del modelo; API y terminal
permiten consultarlas sin que respalden la síntesis generada.

131 pruebas conjuntas (99 previas + 32 nuevas). Se comprueba un turno completo:
texto local privado no aparece en interpretación, generación, revisión ni historial
del LLM. API y terminal respetan permiso local. Cuatro extractos CEPAL contrastados
por offsets, cero llamadas a Groq. Dos resultados Fed History solo bibliográficos.

Comparación local: seis preguntas históricas pasan de 16 a 24 extractos candidatos;
una ficticia sigue sin evidencia. La mejora no prueba pertinencia suficiente.
Muestra Groq final: Bernanke/Gran Depresión insuficiente (4,97 s; 4.527 tokens),
Bretton Woods suficiente (6,69 s; 6.406 tokens), Zorvania insuficiente (3,04 s;
2.373 tokens). Con esperas por cuotas, los dos últimos turnos tardan unos 65 s.
Referencia final contrastada en SQLite, PDF físico p.61. Corregidos alias global
y una inversión oro/dólar detectada en una respuesta intermedia; revisión humana
y recuperación histórica más específica siguen necesarias.

Sin cambios del corpus: SQLite 5.866.487.808 bytes, esquema 5, 242 documentos,
78.411 fragmentos; mismo FAISS 5388652528538190073 y hash b75009a2…bb67e.
Mismos hashes docentes. Libro privado nuevo de cuotas separado del corpus,
sin textos ni credenciales. `.env`, copias, cuotas, datos, modelos y salidas fuera de Git.

Primer checkpoint 424d606 sincronizado con el remoto privado. El commit final y
su sincronización se verifican con Git, sin guardar el hash autorreferente aquí.
Informe: `permisos_documentales.md`; tabla: `registro_documental_permisos.md`;
resultados detallados privados en outputs y .cache.

Pendientes materiales: 32 incertidumbres; saldo histórico de dos BIS; ZDR de cuenta
no comprobado; resolver permiso o retirada de copias/vectores heredados con
prohibición de almacenamiento antes de distribuir un corpus/índice. El bloqueo
textual no regulariza su conservación. No se ha avanzado al frontend definitivo.
