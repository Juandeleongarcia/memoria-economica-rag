"""Lectura XML streaming de XLSX: conserva el lexema decimal guardado por Excel."""
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile

NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'


def indice_columna(ref):
    n=0
    for c in ref:
        if not c.isalpha():break
        n=n*26+ord(c.upper())-64
    return n-1


def hojas(ruta):
    with ZipFile(ruta) as z:
        return [s.attrib['name'] for s in ET.fromstring(z.read('xl/workbook.xml')).iter(NS+'sheet')]


def filas(ruta,hoja):
    with ZipFile(ruta) as z:
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            with z.open('xl/sharedStrings.xml') as f:
                for _,e in ET.iterparse(f,events=('end',)):
                    if e.tag==NS+'si':shared.append(''.join(t.text or '' for t in e.iter(NS+'t')));e.clear()
        relaciones={r.attrib['Id']:r.attrib['Target'] for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        wb=ET.fromstring(z.read('xl/workbook.xml'))
        s=next(x for x in wb.iter(NS+'sheet') if x.attrib['name']==hoja)
        target=relaciones[s.attrib[REL]];nombre=target.lstrip('/') if target.startswith('/') else str(PurePosixPath('xl')/target)
        with z.open(nombre) as f:
            for _,e in ET.iterparse(f,events=('end',)):
                if e.tag!=NS+'row':continue
                row=[]
                for c in e:
                    if c.tag!=NS+'c':continue
                    i=indice_columna(c.attrib['r']);row.extend([None]*max(0,i+1-len(row)))
                    v=c.find(NS+'v');s=v.text if v is not None else None
                    if c.attrib.get('t')=='s' and s is not None:s=shared[int(s)]
                    elif c.attrib.get('t')=='inlineStr':s=''.join(t.text or '' for t in c.iter(NS+'t'))
                    # Los errores Excel son incidencias, no ausencias ni ceros.
                    row[i]=s
                yield int(e.attrib['r']),row
                e.clear()
