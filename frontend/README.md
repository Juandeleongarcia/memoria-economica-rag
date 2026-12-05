# Frontend web personalizado

Directorio reservado para HTML, CSS y JavaScript del navegador.
En esta fase no hay `index.html`, diseño definitivo ni comportamiento de chat.

## Organización prevista

- HTML: futura estructura de la aplicación en este directorio.
- `css/`: estilos y presentación visual.
- `js/`: interacción, peticiones al backend y gráficos Plotly.js.
- `assets/`: recursos estáticos y, cuando se autorice, bibliotecas locales.

Se han acordado una interfaz conversacional propia, gráficos económicos
interactivos, tablas comparativas, historial y un panel de fuentes verificables.
Estas características están planificadas, no implementadas.

El frontend solo se comunicará con el backend FastAPI. No contendrá claves,
configuración privada, clientes de Groq ni lógica que invente cifras económicas.
La respuesta del backend será la fuente de valores, unidades y referencias.

Plotly.js está acordado, pero su versión, descarga e integración se resolverán en
la fase de interfaz. No se ha instalado el paquete Python `plotly`: el componente
elegido es la biblioteca JavaScript. No se ha introducido npm, un framework de
frontend ni un proceso de compilación. Se prevé servir los archivos desde FastAPI
en el mismo origen, sin depender de un CDN durante las consultas.

Consultar `../docs/arquitectura.md` para el diseño completo y su estado.
