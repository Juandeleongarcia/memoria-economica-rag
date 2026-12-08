"""Presupuesto conservador en memoria; headers y consumo real, sin tokenizador remoto."""
from collections import deque
import json
from time import monotonic
from ...llm.errores import ErrorLimiteGroq


class Presupuesto:
    def __init__(self):
        self.ventana=deque();self.remaining=None;self.cabeceras_hasta=0.;self.bloqueado_hasta=0.

    def comprobar(self,pregunta,instrucciones,esquema):
        ahora=monotonic()
        while self.ventana and self.ventana[0][0]<ahora-60:self.ventana.popleft()
        # Estimación, NO tokens medidos de GPT-OSS. Incluye esquema, salida y margen.
        schema=json.dumps(esquema.model_json_schema(),ensure_ascii=False) if esquema else ''
        # Aproximación contrastada con las muestras reales en español; la reserva
        # adicional cubre salida (máximo 1.024) y margen. El servidor manda en cuota.
        reserva=int(len((pregunta+instrucciones+schema).encode('utf-8'))/3.8)+1100
        if reserva>7800:raise ErrorLimiteGroq(60)
        gastado=sum(x[1] for x in self.ventana)
        if ahora<self.bloqueado_hasta:raise ErrorLimiteGroq(round(self.bloqueado_hasta-ahora,1))
        if gastado+reserva>7800 or len(self.ventana)>=28:
            espera=60-(ahora-self.ventana[0][0]) if self.ventana else 60
            raise ErrorLimiteGroq(round(max(1,espera),1))
        if ahora<self.cabeceras_hasta and self.remaining is not None and reserva>self.remaining:
            raise ErrorLimiteGroq(round(max(1,self.cabeceras_hasta-ahora),1))
        return reserva

    def registrar(self,resultado):
        ahora=monotonic();self.ventana.append((ahora,resultado.tokens_total))
        h=resultado.cuotas
        try:
            self.remaining=int(h['x-ratelimit-remaining-tokens'])
            # 60 s es cota conservadora si el formato de reset es desconocido.
            self.cabeceras_hasta=ahora+60
        except (KeyError,ValueError):pass

    def limitar(self,error):
        self.bloqueado_hasta=monotonic()+(error.reintentar_en_segundos or 60)
