"""Video del Cóndor para un stand de exposicion: 1920x1536, 30 cuadros/s, ~2 min, sin locucion, con musica.

Muestra el simulador funcionando sobre el MAPA FICTICIO (País Azul contra País Rojo, los dos bandos conducidos por
el adversario automatico) con las fotos reales de aviones, helicopteros, buques, tanques, radares y armas, al estilo
del video del simulador IGLA-S: rotulos con barra amarilla, sello «MODO DEMOSTRACIÓN», escudo de la DIDA, portada y
cierre. No usa la base del aula: crea una propia en dist/video/stand/ (dist/ no va al repositorio).

Tres pasos, que tambien se pueden correr por separado:
  1. stand_preparar.py  base de datos del video, cuenta de director y ejercicio en el mapa ficticio
  2. stand_grabar.py    graba cada escena con Chrome (tiempo virtual: 30 cuadros/s fluidos), servidor en el 8131
  3. stand_montar.py    rotulos, camara, fundidos, portada, cierre y musica -> Condor_stand_1920x1536.mp4

    backend\\venv\\Scripts\\python tools/video/video_stand.py              # todo (unos 40 min)
    backend\\venv\\Scripts\\python tools/video/video_stand.py --solo-montar  # rearma el MP4 con lo ya grabado
"""

import argparse
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
PY = sys.executable
PUERTO = 8131


def correr(script: str, *args: str) -> None:
    subprocess.run([PY, str(AQUI / script), *args], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo-montar", action="store_true", help="no graba: arma el video con las escenas ya grabadas")
    a = ap.parse_args()
    if not a.solo_montar:
        correr("stand_preparar.py")
        entorno = dict(os.environ, SIMULADOR_DB=str(RAIZ / "dist" / "video" / "stand" / "stand.db"),
                       SIMULADOR_RESPALDO_HORAS="0")
        servidor = subprocess.Popen([PY, "-m", "app.servidor", "--port", str(PUERTO)], cwd=RAIZ / "backend", env=entorno)
        try:
            for _ in range(120):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{PUERTO}/", timeout=2)
                    break
                except OSError:
                    time.sleep(1)
            correr("stand_grabar.py")
        finally:
            servidor.terminate()
            servidor.wait(timeout=30)
    correr("stand_montar.py")


if __name__ == "__main__":
    main()
