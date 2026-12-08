import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pointsWithGaps,safeURL,secret,escapePlotly,decimal} from '../frontend/js/core.js';
test('huecos anuales quedan como null y los decimales no se recalculan',()=>{const p=pointsWithGaps([{fecha:'2000-01-01',valor:'1.000000000000001'},{fecha:'2002-01-01',valor:'3'}],'A');assert.equal(p.length,3);assert.equal(p[1].valor,null);assert.equal(p[0].valor,'1.000000000000001');});
test('calendario trimestral explícito y frecuencia irregular conservada',()=>{assert.equal(pointsWithGaps([{fecha:'2000-01-01',valor:'1'},{fecha:'2000-07-01',valor:'3'}],'Q')[1].fecha,'2000-04-01');assert.equal(pointsWithGaps([{fecha:'2000-01-01',valor:'1'},{fecha:'2000-07-01',valor:'3'}],'IRREGULAR').length,2);});
test('enlaces activos limitados a http(s) sin credenciales',()=>{for(const u of ['javascript:alert(1)','data:text/html,test','file:///C:/privado',['https:',String.fromCharCode(47,47),'user',':','password','@example.org'].join('')])assert.equal(safeURL(u),null);assert.equal(safeURL('https://example.org'),'https://example.org/');});
test('texto de gráficos y representación exacta',()=>{assert.equal(escapePlotly('<img onerror="x">'),'&lt;img onerror=&quot;x&quot;&gt;');assert.equal(decimal('123456789012345.123456'),'123456789012345,123456');assert.equal(decimal(null),'—');});
test('no persistir o enviar patrones de credenciales',()=>{assert.equal(secret('GROQ_API_KEY=valor ficticio'),true);assert.equal(secret('PIB de España'),false);});

test('una separación extensa nunca dibuja continuidad ficticia',()=>{const r=pointsWithGaps([{fecha:'1900-01-01',valor:'1'},{fecha:'2099-01-01',valor:'2'}],'M');assert.ok(r.some(p=>p.valor===null));assert.equal(r.at(-1).valor,'2');});
