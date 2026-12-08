# Revisión documental y aprovechamiento legítimo del corpus

Revisión: **8 de diciembre de 2026**. Punto de partida: `86be64e`, 242 documentos
procesados y 23 permisos remotos registrados. No se adquirieron nuevas fuentes
económicas ni modelos. La investigación de políticas oficiales es preparatoria;
durante una consulta económica la recuperación continúa siendo exclusivamente local.

## Resultado y significado de las cifras

Se registran **242 decisiones individuales**, vinculadas a documento, fuente y
SHA-256 del archivo. Cada una incluye motivo, condiciones, URL oficial, enlace
original, fecha, páginas con avisos y huellas de esos textos. La tabla de lectura
está en [registro individual](registro_documental_permisos.md); la decisión completa
está en `config/permisos_contexto.json`. No hay autorización por dominio ni por
disponibilidad pública. Una nueva versión del archivo requiere otra revisión.

| Categoría principal, mutuamente excluyente | Documentos |
|---|---:|
| Dominio público declarado por el titular Board; solo su contenido propio | 12 |
| Licencia abierta CC BY / CC BY IGO explícita | 8 |
| Reutilización bajo condiciones | 66 |
| Cita o extractos limitados | 27 |
| Restricciones expresas | 97 |
| Situación insuficientemente determinada o conflictiva | 32 |
| Total | **242** |

Los permisos parciales/condicionados reúnen **93 documentos** (66 + 27); no son
93 autorizaciones remotas adicionales. Hay **106 concesiones documentales** para
extractos remotos, frente a las 23 iniciales. **104** permiten seleccionar nuevo
contexto: los informes BIS 2020 y 2022 permanecen bloqueados porque la v1 no
registraba íntegramente los extractos enviados y no puede certificarse su saldo.
No se presume un saldo nuevo ni se reinicia su límite. Esta distinción también
figura en el endpoint de recursos.

Otros **33 documentos** tienen permiso suficiente únicamente para literal privado
local. Con los dos informes BIS temporalmente bloqueados, son **35 documentos de
aprovechamiento textual exclusivamente local en el estado actual**. Los otros
**103** ofrecen solo bibliografía. De estos últimos, cinco están excluidos además
de la recuperación textual: libro de Fundación BBVA, EBRD 1999 y tres discursos RBI.

No se autoriza al programa a enviar obras completas ni a redistribuir originales.
Esto es una limitación del uso implementado; algunas licencias abiertas sí permiten
reutilizaciones más amplias que el programa no realiza. Compartir la aplicación,
publicar una respuesta o explotar el corpus comercialmente exige revisar su alcance.

## Método y fuentes oficiales

Se cruzó el inventario real de SQLite con los originales locales, títulos,
instituciones y hashes. Se buscaron avisos en **todas las páginas**, incluidos
colofones finales, y se leyeron los avisos y excepciones pertinentes. No se afirma
haber releído íntegramente el contenido económico de los 242 trabajos. Se revisó
también el origen de cada documento: 242 comprobaciones HEAD, 214 respuestas 200,
26 respuestas 403 y dos 404. HTTP 200 no prueba una licencia; 403/404 tampoco
anulan una concesión explícita en la copia identificada. No se eludieron bloqueos.
La herramienta de comprobación excluye futuras peticiones automatizadas a FRASER
tras conocer su prohibición de bots. No debe reejecutarse una adquisición masiva
sin revisar las condiciones de cada sitio.

Decisiones relevantes y excepciones:

- **Banco de España, 36 obras**: avisos docentes/no lucrativos y
  [aviso institucional](https://www.bde.es/wbe/es/pie/aviso-legal/), tras revisar cada
  identidad y posibles excepciones. Se localizaron concesiones en páginas finales
  que la búsqueda anterior, limitada a ocho páginas, no encontraba.
- **BIS, 23 informes propios**: [condiciones oficiales](https://www.bis.org/about/terms-conditions).
  Se limita el uso a 400 palabras y al 10% de la obra, con atribución, vínculo al
  original y aviso de traducción no oficial. Ambos límites se aplican conjuntamente.
  El discurso de Kuroda alojado en BIS no se trata como obra BIS: se contrastó con
  [la misma intervención en BoJ](https://www.boj.or.jp/en/about/press/koen_2019/ko190723a.htm).
- **BCE**: informes institucionales y discurso Draghi separados del Occasional
  Paper 305, con autores y autorización previa exigida en su p.47. Prevalecen las
  excepciones de [la política BCE](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html).
- **Board frente a bancos regionales**: dos discursos Bernanke y diez informes
  originales del Board se apoyan en [la declaración del titular](https://www.federalreserve.gov/disclaimer.htm).
  No se extiende a los 62 artículos de
  [Federal Reserve History](https://www.federalreservehistory.org/terms-of-use),
  cuya reproducción/transmisión se reserva. FRASER es el alojamiento de copias,
  no quien concede dominio público sobre cualquier material que contiene.
- **ADB**: cuatro ediciones con CC BY 3.0 IGO explícita; la edición 1997–1998
  ADB/Oxford conserva restricciones y una excepción para investigación/estudio
  privado. [ADB exige atender a cada publicación](https://www.adb.org/terms-use).
  Tres obras Banco Mundial tienen CC BY IGO en su propia página; otras cinco no se
  aprueban por analogía ni por la etiqueta Public Disclosure Authorized.
- **OIT**: Global Wage Report 2024–25, p.3, CC BY 4.0, con exclusión de terceros y
  avisos de adaptación/traducción. Se conservan esos avisos en las referencias y
  en la respuesta. [Política de derechos](https://www.ilo.org/global/copyright/lang--en/index.htm).
- **HFS**: Data Notes de Kurt Schuler permite expresamente hasta 1.000 palabras
  con crédito (p.2). Esa concesión no se extiende al artículo Cato ni a las bases HFS.
  **IMF** permite extractos de investigación/enseñanza no comercial hasta 1.000
  palabras o un cuarto de la obra, lo menor, con cita completa. La prohibición de
  entrenar LLM no se confunde con inferencia; Groq no recibe autorización para
  entrenamiento. [Condiciones IMF](https://www.imf.org/en/About/copyright-and-terms.).
- **BoJ/IMES**: [BoJ](https://www.boj.or.jp/en/copyright.htm) permite reproducción
  no comercial con crédito y sin alterar el original; excluye IMES.
  [IMES](https://www.imes.boj.or.jp/en/imesnotice_r.html) permite cita pero reserva
  copia/reproducción: solo se habilita cita literal local, no copia al proveedor.
- **UNCTAD**: la concesión propia de cita/reimpresión de Africa Report 2010 (p.3)
  no se extiende a otros seis informes con reserva de derechos. Debe revisarse la
  solicitud de remisión de una publicación al secretariado antes de publicar citas;
  no se envió ningún mensaje ni se publicó una reimpresión.
- **CEPAL**: [condiciones del repositorio](https://repositorio.cepal.org/info/terms-use)
  y avisos individuales no equiparan al alumno con gobiernos de Estados miembros.
  Se permite únicamente consulta privada local bajo los términos aplicables, sin
  adaptación ni transmisión a Groq. RIETI y BoE también quedan en uso privado local.
- **Incertidumbres conservadas**: doce AEHN sin licencia verificable; alcance
  documental NC/SA de JST no resuelto; capítulos/artículos universitarios con mero
  openAccess o sin concesión; política LSE nueva no aplicada retroactivamente;
  Keynes de dominio público estadounidense no declarado automáticamente libre en
  España. En Gardner/LSE el propio PDF contradice CC BY (p.2) con CC BY-NC-ND
  (pp.1 y 3): no se eligió la licencia más amplia. La política RBI combina permiso
  de reproducción con restricciones de caching/deep linking: bloqueo textual.

## Tratamiento por Groq

Se consultaron el [Services Agreement](https://console.groq.com/docs/legal/services-agreement),
modificado el 22/06/2026, y [Your Data](https://console.groq.com/docs/your-data).
El acuerdo 4.2 impide entrenamiento/fine-tuning de entradas/salidas sin autorización
explícita del cliente. El apartado 8.1 concede derechos limitados a prestar el
servicio, incluidos afiliados, subencargados y contratistas. No concede derechos
que el cliente no tenga sobre una obra: por eso las licencias dudosas, ND o
limitadas a uso personal no se amplían para el proveedor remoto.

La inferencia no conserva contenido por defecto, pero puede haber registros por
fiabilidad/abuso durante hasta 30 días, o más por obligación legal. Los metadatos de
uso se conservan; los datos retenidos se almacenan en EE.UU. No se ha comprobado ni
activado ZDR de la cuenta. `store=False` no demuestra ZDR. No se activaron batch,
fine-tuning, navegación, entrenamiento, modelos alternativos ni servicios de pago.

## Implementación y límites de salida

`PoliticaPermisos` exige decisiones v2 explícitas por SHA, documento y fuente. La
categoría no concede permiso: se comprueban `groq_extractos`, `local_extractos` y
`recuperacion_textual` como booleanos estrictos. Un registro ausente/inválido bloquea
la salida documental. El script antiguo de concesiones por regex se sustituyó por
un **validador** que no aprueba nuevas obras.

Antes de generación, revisión y reparación se relee el registro y se coteja el
fragmento vigente con SQLite: identidad, huella de texto, subcadena literal,
metadatos canónicos y extensión. La comprobación ocurre también antes de reutilizar
una etapa en caché. Máximo cuatro extractos de 1.000 caracteres y 1.800 caracteres
conjuntos por obra/consulta. No se envía una obra breve completa. Se excluyen tablas,
bibliografías, avisos legales y material de terceros identificable.

Para concesiones con límites cuantificados, `cuotas_extractos.sqlite3` reserva antes
de la red el total de palabras nuevas por obra. Es transaccional, persistente y
privado. Repetir exactamente un extracto no vuelve a descontarlo; ventanas distintas
solapadas se cuentan enteras, de forma conservadora. Los fallos de red no devuelven
la reserva. Un saldo agotado se descarta al seleccionar contexto y se vuelve a
comprobar al enviar. **No borrar el libro ni el indicador de saldo histórico para
restaurar artificialmente permisos.**

Las tarjetas locales no entran en prompts, ni resúmenes, ni historial del LLM.
Muestran hasta 400 caracteres literales cuando existe permiso local suficiente;
en otro caso solo bibliografía y motivo. No respaldan una respuesta generada.
Disponibles en `evidencias_locales`, endpoint de consulta y comando `/locales`.
`POST /api/busqueda-local` y `--busqueda-local` recuperan sin interpretar ni generar
con Groq. Las cinco exclusiones textuales se aplican también en el buscador general
antes de cargar fragmentos. Una cita bibliográfica no habilita extracción textual.
`scripts/buscar_documentos.py` también presenta tarjetas reguladas por permiso:
no muestra por defecto el texto íntegro que usa internamente el recuperador.

## Fragmentos y cobertura efectiva

Partición de los **78.411 fragmentos existentes**, sin regenerarlos:

| Destino por permiso y estado | Fragmentos |
|---|---:|
| Obras habilitadas para seleccionar extractos Groq | 54.939 |
| Licencia únicamente local | 14.219 |
| BIS con saldo previo pendiente; uso privado local | 634 |
| Solo referencia bibliográfica | 6.098 |
| Excluidos de recuperación textual | 2.521 |

Dentro de los 54.939 hay **43.602 fragmentos con al menos una ventana narrativa
candidata** que supera los filtros de contenido/extensión. Para uso exclusivamente
local hay **11.776** (11.207 + 569) con ventana literal candidata, dentro de los
14.853 fragmentos locales actuales. No son textos autorizados íntegros: cada uso
debe superar de nuevo literalidad, pertinencia, condiciones y cuota disponible.
Tampoco son 43.602 envíos simultáneamente permitidos; los topes acumulados siguen
limitando el uso de cada obra. Una ventana detectada no certifica terceros no rotulados.

Los ámbitos editoriales de las 104 obras con nuevo contexto incluyen España,
Europa, EEUU y mundo, más Japón, India, China, América Latina y África. Hay
antecedentes anteriores a 1900 y material hasta 2026. Algunos informes contienen
previsiones hasta 2028: no son hechos históricos observados. Estos ámbitos son
metadatos de obra, no validación factual de cada fragmento ni cobertura uniforme.
Persiste una pérdida importante de historia colonial africana, URSS, India y
episodios estadounidenses concretos al bloquear trabajos especializados. La base
cuantitativa y sus metodologías no se amplían ni cambian por esta revisión.

## Pruebas y resultados reales

**131 pruebas de regresión**: 99 previas y 32 añadidas. Incluyen suplantación de
fuente/identidad/SHA, texto modificado, original corrupto, versión desconocida,
revocación entre etapas/en caché/en reparación, topes absolutos/porcentuales,
persistencia/idempotencia/atomicidad de reservas, aislamiento de tarjetas en un
turno completo, API local y exclusión anterior a cargar textos. No usan claves ni
llamadas reales. Los pequeños vectores generados por fixtures son sintéticos en
directorios temporales; no regeneran el E5 ni el FAISS del corpus.

La comparación local repitió siete consultas. En las seis históricas reales, las
ventanas seleccionadas pasan de **16 a 24**; en la consulta ficticia hay vecinos
semánticos pero no evidencia para responder. El conteo mide disponibilidad, no
relevancia probada. Además del permiso cambió la búsqueda de candidatos autorizados
cuando ya había un resultado admisible; no es una comparación de un único factor.

| Consulta | Antes, extractos seleccionados | Después |
|---|---:|---:|
| Gran Depresión y mecanismos internacionales | 3 | 4 |
| Bretton Woods | 3 | 4 |
| Crisis del petróleo en los setenta | 1 | 4 |
| Reformas de India de 1991 | 4 | 4 |
| Deuda latinoamericana en los ochenta | 4 | 4 |
| Reconstrucción japonesa | 1 | 4 |

Las dos consultas Groq iniciales fueron abstención (Gran Depresión) y parcial
(Bretton Woods). Tras ampliar permisos, Gran Depresión **sigue sin apoyo seleccionado
suficiente**; no se presenta la ampliación como mejora general de respuestas.
Se detectaron y corrigieron el alias mundial `global` y una inversión oro/dólar en
una respuesta intermedia. Esta última tenía cita válida y había pasado la revisión
del LLM: se añadió una guardia determinista conservadora y regresión específica.
No garantiza detectar toda inversión semántica posible.

Muestra final con el mismo `openai/gpt-oss-120b`:

| Pregunta | Estado devuelto | Tokens | Latencia del intento final | Tiempo total con cuotas |
|---|---|---:|---:|---:|
| Bernanke, patrón oro y transmisión de la depresión | insuficiente | 4.527 | 4,97 s | 5,03 s |
| Cambios monetarios de Bretton Woods | suficiente | 6.406 | 6,69 s | 65,04 s |
| Ducado ficticio de Zorvania | insuficiente | 2.373 | 3,04 s | 64,13 s |

Total de esa muestra: seis generaciones/interpretaciones/revisiones y **13.306
tokens**, sin otro modelo ni conocimiento remoto. Los tiempos completos incluyen
esperas por cuota; no prometer latencia de cinco segundos durante la defensa.
La referencia final de Bretton Woods, `D3712738598806341261`, se contrastó de nuevo
con el texto y offsets originales: BdE, *Crisis cambiarias y políticas de intervención
en España, 1880–1975*, página física PDF 61. La aceptación del revisor no equivale
a una garantía de corrección factual exhaustiva.

Consulta local real sobre industrialización centroamericana: ocho resultados,
cuatro extractos literales permitidos (CEPAL) y cuatro referencias bibliográficas,
**cero llamadas Groq**. Los cuatro literales se contrastaron por ID y offsets con
SQLite. Los resultados completos permanecen privados en `outputs/` y `.cache/`.

## Conservación, riesgos y reproducción

SQLite económico conserva esquema 5, **5.866.487.808 bytes**, 242 documentos y
78.411 fragmentos. Se abrió en modo solo lectura. Se conserva el índice FAISS
`5388652528538190073`, SHA-256
`b75009a26b5fbbea50eecbffd9e15f600f9611244a8991327e5a6a5f5c8bb67e`.
No se reconstruyó SQLite, no se regeneraron embeddings ni se modificó `enunciado`;
sus tres hashes coinciden con el punto de partida. Solo se añade un libro privado
de cuotas, separado del corpus y de las conversaciones.

Las copias/vectores heredados de las obras con prohibición de almacenamiento siguen
físicamente presentes, pero excluidos de búsqueda textual. Esto **no regulariza
su conservación**: resolver permiso o retirada controlada antes de distribuir un
paquete de corpus/índice. No se redistribuyen esos artefactos en GitHub. Las 32
incertidumbres requieren aclaración del titular o una licencia inequívoca; no se
eluden mediante resúmenes. ZDR de Groq y permisos para difusión pública siguen
pendientes. La autoría de terceros no señalada y la suficiencia de recuperación
siguen requiriendo revisión humana.

Comandos desde la raíz del proyecto (sin adquirir fuentes ni modelos):

```powershell
.\.venv\Scripts\python.exe scripts\revisar_permisos_contexto.py
.\.venv\Scripts\python.exe scripts\revisar_permisos_contexto.py --fragmentos
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts\chat_rag.py --busqueda-local "Industrialización de Centroamérica entre 1960 y 1980"
```

`--fragmentos` escribe un informe privado en `outputs/auditoria_permisos.json`.
`comprobar_permisos_reales.py --fase despues` solo recupera localmente; añadir
`--groq` hace dos consultas reales y consume cuota. No ejecutar `--fase antes`
sobre el registro nuevo pretendiendo que sea una medición anterior. Las mediciones
originales de esta revisión se conservan privadas. No reconstruir índices ni
reiniciar cuotas para repetir pruebas.
