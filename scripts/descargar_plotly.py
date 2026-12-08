"""Adquisición explícita de biblioteca MIT, nunca invocada al iniciar la app.

No adquiere fuentes económicas. Versión fija oficial; se registran hashes locales.
"""
import hashlib
import json
import ssl
import httpx
import truststore
from memoria_economica.rag.ingesta.adquisicion import RAIZ

VERSION='4.3.1'
ARCHIVOS={
    'plotly-basic.min.js':f'https://cdn.plot.ly/plotly-basic-{VERSION}.min.js',
    'plotly-locale-es.js':f'https://raw.githubusercontent.com/plotly/plotly.js/v{VERSION}/dist/plotly-locale-es.js',
    'LICENSE.plotly.txt':f'https://raw.githubusercontent.com/plotly/plotly.js/v{VERSION}/LICENSE',
}


def main():
    carpeta=RAIZ/'frontend/assets/vendor';carpeta.mkdir(parents=True,exist_ok=True)
    manifiesto={'version':VERSION,'licencia':'MIT','repositorio':'https://github.com/plotly/plotly.js','archivos':{}}
    with httpx.Client(verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),trust_env=False,timeout=60,follow_redirects=True) as cliente:
        for nombre,url in ARCHIVOS.items():
            r=cliente.get(url);r.raise_for_status();datos=r.content
            if not 50<len(datos)<3_000_000:raise ValueError('Tamaño inesperado de biblioteca')
            (carpeta/nombre).write_bytes(datos)
            manifiesto['archivos'][nombre]={'url':url,'bytes':len(datos),'sha256':hashlib.sha256(datos).hexdigest()}
    (carpeta/'manifest.json').write_text(json.dumps(manifiesto,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifiesto,ensure_ascii=False))


if __name__=='__main__':main()
