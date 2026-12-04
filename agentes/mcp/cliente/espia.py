"""Proxy STDIO transparente: registra las líneas reales sin alterar el protocolo."""
import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--traza', required=True, type=Path)
    parser.add_argument('comando', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    comando = args.comando[1:] if args.comando[:1] == ['--'] else args.comando
    if not comando:
        parser.error('Falta el comando del servidor')
    args.traza.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    with args.traza.open('a', encoding='utf-8') as log:
        proceso = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

        def copiar(origen, destino, direccion):
            try:
                for linea in iter(origen.readline, b''):
                    with lock:
                        try:
                            mensaje = json.loads(linea)
                        except (ValueError, UnicodeError):
                            mensaje = None
                        evento = {'ts_ns': time.time_ns(), 'monotonic_ns': time.monotonic_ns(),
                                  'direccion': direccion, 'bytes': len(linea), 'mensaje': mensaje}
                        if mensaje is None:
                            evento['raw'] = linea.decode('utf-8', errors='replace')
                        log.write(json.dumps(evento, ensure_ascii=False) + '\n')
                        log.flush()
                    destino.write(linea)
                    destino.flush()
            except (BrokenPipeError, OSError):
                pass
            finally:
                if direccion == 'cliente->servidor':
                    destino.close()

        entrada = threading.Thread(target=copiar, args=(sys.stdin.buffer, proceso.stdin, 'cliente->servidor'), daemon=True)
        entrada.start()
        try:
            copiar(proceso.stdout, sys.stdout.buffer, 'servidor->cliente')
        finally:
            if proceso.poll() is None:
                proceso.terminate()
            try:
                proceso.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.wait()
    return proceso.returncode


if __name__ == '__main__':
    sys.exit(main())
