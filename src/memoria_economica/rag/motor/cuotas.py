"""Presupuesto conservador en memoria; headers y consumo real, sin tokenizador remoto."""
from collections import deque
import json
import re
from time import monotonic
from ...llm.errores import ErrorLimiteGroq


def duracion(valor,por_defecto=60.):
    text=str(valor or '').strip();parts=re.findall(r'(\d+(?:\.\d+)?)(ms|s|m|h|d)',text)
    if parts and ''.join(n+u for n,u in parts)==text:return sum(float(n)*{'ms':.001,'s':1,'m':60,'h':3600,'d':86400}[u] for n,u in parts)
    return por_defecto


class Presupuesto:
    def __init__(self):
        self.ventana=deque();self.remaining=None;self.cabeceras_hasta=0.;self.bloqueado_hasta=0.
        self.limite_tokens=7800;self.solicitudes_restantes=None;self.reset_diario=0.

    def comprobar(self,pregunta,instrucciones,esquema):
        ahora=monotonic()
        while self.ventana and self.ventana[0][0]<ahora-60:self.ventana.popleft()
        # Estimación, NO tokens medidos de GPT-OSS. Incluye esquema, salida y margen.
        schema=json.dumps(esquema.model_json_schema(),ensure_ascii=False) if esquema else ''
        # Aproximación contrastada con las muestras reales en español; la reserva
        # adicional cubre salida (máximo 1.024) y margen. El servidor manda en cuota.
        reserva=int(len((pregunta+instrucciones+schema).encode('utf-8'))/3.8)+1100
        if reserva>self.limite_tokens:raise ErrorLimiteGroq(60)
        if self.solicitudes_restantes==0 and ahora<self.reset_diario:raise ErrorLimiteGroq(max(1,round(self.reset_diario-ahora,1)))
        gastado=sum(x[1] for x in self.ventana)
        if ahora<self.bloqueado_hasta:raise ErrorLimiteGroq(round(self.bloqueado_hasta-ahora,1))
        if len(self.ventana)>=28 or self.remaining is None and gastado+reserva>self.limite_tokens:
            espera=60-(ahora-self.ventana[0][0]) if self.ventana else 60
            raise ErrorLimiteGroq(round(max(1,espera),1))
        disponible=self.remaining if ahora<self.cabeceras_hasta else self.limite_tokens
        if self.remaining is not None and reserva>disponible:
            raise ErrorLimiteGroq(round(max(1,self.cabeceras_hasta-ahora),1))
        return reserva

    def registrar(self,resultado):
        ahora=monotonic();cached=getattr(resultado,'tokens_entrada_cache',None)
        self.ventana.append((ahora,resultado.tokens_total-(cached if type(cached) is int and 0<=cached<=resultado.tokens_total else 0)))
        h=resultado.cuotas
        try:
            self.limite_tokens=max(1,min(7800,int(h.get('x-ratelimit-limit-tokens',8000))))
            self.remaining=max(0,min(self.limite_tokens,int(h['x-ratelimit-remaining-tokens'])))
            self.cabeceras_hasta=ahora+max(.001,duracion(h.get('x-ratelimit-reset-tokens')))
        except (KeyError,ValueError):pass
        try:
            self.solicitudes_restantes=max(0,int(h['x-ratelimit-remaining-requests']))
            self.reset_diario=ahora+duracion(h.get('x-ratelimit-reset-requests'),86400.)
        except (KeyError,ValueError):pass

    def limitar(self,error):
        self.bloqueado_hasta=monotonic()+(error.reintentar_en_segundos or 60)
