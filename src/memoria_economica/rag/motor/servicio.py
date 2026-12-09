"""Un único hilo propietario de SQLite, E5, FAISS y Groq por proceso."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from threading import BoundedSemaphore
from .local import MotorLocal as MotorRAG


class ServicioOcupado(Exception):pass
class ServicioNoDisponible(Exception):pass


class ServicioRAG:
    def __init__(self, fabrica=MotorRAG):
        self.fabrica=fabrica;self.motor=None;self.preparado=False;self.error=False
        self._executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='motor-rag')
        self._huecos=BoundedSemaphore(2)

    def _ejecutar(self,metodo,args):
        try:
            if self.motor is None:self.motor=self.fabrica()
            self.preparado=True;self.error=False
            if metodo=='preparar':return self.motor.estado()
            if metodo.startswith('conversaciones.'):
                return getattr(self.motor.conversaciones,metodo.split('.')[1])(*args)
            return getattr(self.motor,metodo)(*args)
        except (KeyError,ValueError):raise
        except Exception:
            self.error=True
            raise ServicioNoDisponible('El motor no pudo completar la operación. Compruebe los recursos locales.') from None

    def ejecutar(self,metodo,*args):
        if not self._huecos.acquire(blocking=False):raise ServicioOcupado('El motor está ocupado; reintente más tarde.')
        futuro=self._executor.submit(self._ejecutar,metodo,args)
        futuro.add_done_callback(lambda _:self._huecos.release())
        try:return futuro.result(timeout=240)
        except TimeoutError:
            raise ServicioNoDisponible('La operación excedió el tiempo máximo; no se repite automáticamente.') from None

    def cerrar(self):
        def cierre():
            if self.motor:self.motor.cerrar()
        self._executor.submit(cierre).result(timeout=60)
        self._executor.shutdown(wait=True,cancel_futures=True)
