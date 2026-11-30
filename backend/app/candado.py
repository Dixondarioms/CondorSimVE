"""Turno del motor: el paso del reloj y las escrituras sobre un ejercicio no se mezclan.

El paso del reloj (engine/tiempo_real.paso, con el adversario automatico pensando) corre en un hilo aparte para no
congelar el servidor: mientras calcula, las pantallas siguen recibiendo posiciones y los pedidos de lectura se
atienden. Lo que escribe en un ejercicio (ordenes, chat, configuracion, adelantar el reloj...) espera con este candado
a que termine el paso en curso, y el paso espera a que termine la escritura: nunca se cruzan a medias (antes lo
garantizaba que el paso bloqueaba todo el servidor mientras duraba, a veces varios segundos con la IA en ejercicios
grandes).

Un candado por bucle de eventos (las pruebas abren uno por cliente)."""

import asyncio

_por_bucle: dict = {}


def motor() -> asyncio.Lock:
    bucle = asyncio.get_running_loop()
    candado = _por_bucle.get(bucle)
    if candado is None:
        if len(_por_bucle) > 32:  # bucles de pruebas ya cerrados
            for b in [b for b in _por_bucle if b.is_closed()]:
                del _por_bucle[b]
        candado = _por_bucle[bucle] = asyncio.Lock()
    return candado
