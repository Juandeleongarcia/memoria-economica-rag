import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pointsWithGaps,safeURL,secret,escapePlotly,decimal,copyText,combinedTable,referenceGroups,unit,compatibleGroups} from '../frontend/js/core.js';
test('huecos anuales quedan como null y los decimales no se recalculan',()=>{const p=pointsWithGaps([{fecha:'2000-01-01',valor:'1.000000000000001'},{fecha:'2002-01-01',valor:'3'}],'A');assert.equal(p.length,3);assert.equal(p[1].valor,null);assert.equal(p[0].valor,'1.000000000000001');});
test('calendario trimestral explícito y frecuencia irregular conservada',()=>{assert.equal(pointsWithGaps([{fecha:'2000-01-01',valor:'1'},{fecha:'2000-07-01',valor:'3'}],'Q')[1].fecha,'2000-04-01');assert.equal(pointsWithGaps([{fecha:'2000-01-01',valor:'1'},{fecha:'2000-07-01',valor:'3'}],'IRREGULAR').length,2);});
test('enlaces activos limitados a http(s) sin credenciales',()=>{for(const u of ['javascript:alert(1)','data:text/html,test','file:///C:/privado',['https:',String.fromCharCode(47,47),'user',':','password','@example.org'].join('')])assert.equal(safeURL(u),null);assert.equal(safeURL('https://example.org'),'https://example.org/');});
test('texto de gráficos y representación exacta',()=>{assert.equal(escapePlotly('<img onerror="x">'),'&lt;img onerror=&quot;x&quot;&gt;');assert.equal(decimal('1234.56789'),'1234,57');assert.equal(decimal(null),'—');});
test('no persistir o enviar patrones de credenciales',()=>{assert.equal(secret('GROQ_API_KEY=valor ficticio'),true);assert.equal(secret('PIB de España'),false);});

test('una separación extensa nunca dibuja continuidad ficticia',()=>{const r=pointsWithGaps([{fecha:'1900-01-01',valor:'1'},{fecha:'2099-01-01',valor:'2'}],'M');assert.ok(r.some(p=>p.valor===null));assert.equal(r.at(-1).valor,'2');});

test('la copia mantiene citas numeradas, decimales y avisos obligatorios',()=>{const t=copyText({respuesta:'Dato [O1]',referencias:[{evidencia_id:'O1',indicador:'Índice de prueba'}],tablas:[{etiqueta:'Datos sintéticos',exportable:true,columnas:['valor'],filas:[{valor:'1.0000000000000001'}]}],limitaciones:['Aviso de adaptación de prueba']});assert.ok(t.includes('Dato [1]'));assert.ok(t.includes('1.0000000000000001'));assert.ok(t.includes('Aviso de adaptación'));});
test('la copia no elude restricciones de exportación ni incluye tarjetas locales',()=>{const t=copyText({respuesta:'Respuesta sintética',tablas:[{etiqueta:'Tabla privada',exportable:false,columnas:['valor'],filas:[{valor:'marca-privada-no-exportable'}]}],evidencias_locales:[{texto:'extracto-local-sin-envio'}]});assert.ok(!t.includes('marca-privada-no-exportable'));assert.ok(!t.includes('extracto-local-sin-envio'));});

test('portada sin estadísticas ni sugerencias y herramientas conservadas en menú secundario',()=>{
 const html=readFileSync(new URL('../frontend/index.html',import.meta.url),'utf8');
 const welcome=html.split('<div id="welcome"')[1].split('<div id="messages"')[0];
 assert.match(welcome,/<h1>¿Qué quieres investigar hoy\?<\/h1>/);
 assert.doesNotMatch(welcome,/<(?:button|p)|knowledge-stats|data-question/);
 const menu=html.split('<details id="secondary-menu"')[1].split('</details>')[0];
 for(const name of ['datos','biblioteca','proyecto'])assert.ok(menu.includes('data-page="'+name+'"'));
 assert.match(html,/aria-controls="sidebar"/);
});

test('todos los selectores DOM fijos de la aplicación tienen destino en el HTML',()=>{
 const html=readFileSync(new URL('../frontend/index.html',import.meta.url),'utf8');
 const js=readFileSync(new URL('../frontend/js/app.js',import.meta.url),'utf8');
 for(const [,id] of js.matchAll(/\$\('([^']+)'\)/g)){
  if(/^series-[01]$/.test(id))continue; // Selectores generados al cargar series.
  assert.ok(html.includes('id="'+id+'"'),'Destino ausente: '+id);
 }
});

test('tabla conjunta mantiene precisión original y referencia por celda',()=>{const a={etiqueta:'País A — Tasa',unidad:'%',frecuencia:'A',columnas:['periodo','valor'],filas:[{periodo:'2011',valor:'1.234567890123',evidencia_id:'O1'}]};const b={...a,etiqueta:'País B — Tasa',filas:[{periodo:'2011',valor:'2.345678901234',evidencia_id:'O2'}]};const t=combinedTable([a,b]);assert.equal(t.filas[0]['País A'],'1.234567890123');assert.equal(t.filas[0].referencias_por_columna['País B'],'O2');assert.equal(combinedTable([a,{...b,unidad:'EUR'}]),null);});
test('citas agrupadas no eliminan referencias y unidades españolas',()=>{const refs=[{evidencia_id:'O1',serie_id:'S1',edicion_id:'V1'},{evidencia_id:'O2',serie_id:'S1',edicion_id:'V1'},{evidencia_id:'D3'}];const groups=referenceGroups(refs);assert.equal(groups.get('O1'),groups.get('O2'));assert.notEqual(groups.get('O1'),groups.get('D3'));assert.equal(unit('GDP growth (annual %)'),'% anual');});

test('dos indicadores en porcentaje no comparten gráfica ni tabla',()=>{const a={etiqueta:'A — tasa',indicador_id:'inflacion',unidad:'%',frecuencia:'A'};const b={...a,etiqueta:'B — tasa'};const c={...a,etiqueta:'A — paro',indicador_id:'desempleo'};assert.deepEqual(compatibleGroups([a,b,c]).map(g=>g.length),[2,1]);});
