import json
import time
import httpx
from pathlib import Path

seleccion = {
    "es": """
Guerra de Corea
Guerra de Vietnam
Guerra del Golfo
Guerra de Irak
Guerra Fría
Guerra de Yom Kipur
Guerra de Afganistán (2001-2021)
Guerra de las Malvinas
Guerra civil española
Segunda Guerra Mundial
Revolución iraní
Primavera Árabe
Revolución mexicana
Revolución rusa
Tratado de Maastricht
Acuerdo de Schengen
Tratado de Libre Comercio de América del Norte
Mercosur
Asociación de Naciones de Asia Sudoriental
OPEP
Fondo Monetario Internacional
Banco Central Europeo
Banco de Pagos Internacionales
Banco Interamericano de Desarrollo
BRICS
G20
G7
Organización para la Cooperación y el Desarrollo Económicos
Canal de Suez
Canal de Panamá
Crisis del canal de Suez
Crisis del petróleo
Crisis económica de Turquía de 2018
Crisis económica de Sri Lanka
Crisis económica de Ecuador de 1999
Dolarización de Ecuador
Corralito
Default
Deuda pública
Déficit presupuestario
Política fiscal
Keynesianismo
Monetarismo
Neoliberalismo
Economía planificada
Economía social de mercado
Capitalismo de Estado
Privatización
Liberalización económica
Desregulación
Austeridad económica
Desempleo
Inflación
Deflación
Hiperinflación
Productividad
Balanza de pagos
Balanza comercial
Tipo de cambio
Devaluación
Ventaja comparativa
Inversión extranjera directa
Deslocalización
Offshoring
Cadenas globales de valor
Economía de Alemania
Economía de Francia
Economía del Reino Unido
Economía de Italia
Economía de Portugal
Economía de Brasil
Economía de México
Economía de Chile
Economía de Colombia
Economía de Venezuela
Economía de Rusia
Economía de India
Economía de Corea del Sur
Economía de Singapur
Economía de Indonesia
Economía de Turquía
Economía de Arabia Saudita
Economía de Nigeria
Economía de Egipto
Economía de Marruecos
Economía de Vietnam
Instituto Nacional de Industria
Planes de Desarrollo de España
Transición española
Reconversión industrial en España
Turismo en España
Sistema bancario español
Banco de España
Cajas de ahorros de España
Desarrollismo
Fordismo
Toyotismo
Tercera revolución industrial
Cuarta revolución industrial
Contenedorización
Revolución digital
Crisis de los semiconductores de 2020-2023
""",
    "en": """
Economic history of Germany
Economic history of France
Economic history of the United Kingdom
Economic history of Brazil
Economic history of Mexico
Economic history of India
Economic history of China
Economic history of Italy
Economic history of the United States
Economic history of South Korea
Economic history of Africa
Economic history of Australia
Economic history of Canada
Economic history of Indonesia
Economic history of Turkey
Economic history of Portugal
Economic history of Chile
Economic history of Israel
Economic history of Iran
Economic history of Poland
Economic history of Sweden
Economic history of Switzerland
Economic history of the Netherlands
Economic history of Taiwan
Economic history of Singapore
Economic history of Malaysia
Economic history of Thailand
Economic history of Vietnam
Economic history of the Philippines
Economic history of New Zealand
Economic consequences of the First World War
Economic history of World War II
Economic warfare
War economy
Military Keynesianism
Cold War economy
1970s energy crisis
Savings and loan crisis
Black Monday (1929)
Panic of 1910–1911
Banking crisis
Great Inflation
Lost Decades
Japanese asset price bubble
Nordic banking crisis
1992 United Kingdom budget
Black Wednesday
Icelandic financial crisis
2012–2013 Cypriot financial crisis
2019–present Lebanese liquidity crisis
Economic liberalisation
Shock therapy (economics)
Five-year plans of China
Five-year plans of the Soviet Union
Miracle on the Han River
Taiwan Miracle
Wirtschaftswunder
Italian economic miracle
Trente Glorieuses
Brazilian Miracle
Mexican Miracle
Chilean miracle
Operation Bootstrap
Import substitution industrialization
Export-oriented industrialization
Asian Infrastructure Investment Bank
European Recovery Program
Single European Act
European single market
European Stability Mechanism
European Exchange Rate Mechanism
Eurodollar
Petrodollar recycling
Special drawing rights
Treasury–Fed Accord
Volcker shock
Planned economy
Resource curse
Dutch disease
Financialization
"""
}

existentes = [
    json.loads(p.read_text(encoding="utf-8"))
    for p in Path("data/raw/wikipedia").glob("*.json")
]

ids = {
    (d["idioma"], d["pageid"])
    for d in existentes
}

titulos = {
    (d["idioma"], d["titulo"].casefold())
    for d in existentes
}

contacto = input("Correo de contacto: ").strip()

headers = {
    "User-Agent": f"MemoriaEconomicaUAX/1.0 ({contacto})"
}

articulos = []
pendientes = []

with httpx.Client(headers=headers, timeout=60) as client:
    for idioma, bloque in seleccion.items():

        lista = [
            t.strip()
            for t in bloque.splitlines()
            if t.strip()
        ]

        lista = [
            t for t in lista
            if (idioma, t.casefold()) not in titulos
        ]

        for i in range(0, len(lista), 20):
            lote = lista[i:i+20]

            try:
                r = client.get(
                    f"https://{idioma}.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "titles": "|".join(lote),
                        "redirects": 1,
                        "prop": "info|pageprops",
                        "inprop": "url",
                        "format": "json",
                        "formatversion": 2,
                        "maxlag": 5
                    }
                )

                r.raise_for_status()
                datos = r.json()

                if "error" in datos:
                    raise RuntimeError(datos["error"])

                for p in datos["query"]["pages"]:
                    if p.get("missing"):
                        pendientes.append(p["title"])
                        continue

                    if "disambiguation" in p.get("pageprops", {}):
                        continue

                    if p.get("ns") != 0:
                        continue

                    clave = (idioma, p["pageid"])

                    if clave in ids:
                        continue

                    ids.add(clave)

                    articulos.append({
                        "idioma": idioma,
                        "pageid": p["pageid"],
                        "titulo": p["title"],
                        "temas": [p["title"]]
                    })

                print(
                    idioma,
                    "| candidatos acumulados:",
                    len(articulos),
                    flush=True
                )

            except Exception as e:
                pendientes.extend(lote)
                print("ERROR:", str(e), flush=True)

            time.sleep(3)

destino = Path("outputs/fase21/ampliacion_final_candidatos.json")

destino.write_text(
    json.dumps({
        "articulos": articulos,
        "pendientes": pendientes
    }, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("SELECCION FINALIZADA")
print("Articulos existentes:", len(existentes))
print("Nuevos candidatos:", len(articulos))
print("Archivo:", destino)
print("No se han modificado los indices")
