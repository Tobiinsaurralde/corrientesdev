#!/usr/bin/env python3
"""Sirve el sitio en local.

El servidor de la biblioteca estándar responde 304 y no entiende Range.
El navegador se queda con el HTML viejo después de un cambio, y corta
los videos. Este proceso no guarda caché y responde rangos.
"""

import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def send_head(self):
        if "If-Modified-Since" in self.headers:
            del self.headers["If-Modified-Since"]
        if "If-None-Match" in self.headers:
            del self.headers["If-None-Match"]
        return super().send_head()

    def do_HEAD(self):
        if self._rango(solo_cabeza=True):
            return
        super().do_HEAD()

    def do_GET(self):
        if self._rango(solo_cabeza=False):
            return
        super().do_GET()

    def _rango(self, solo_cabeza):
        pedido = self.headers.get("Range")
        if not pedido or not pedido.startswith("bytes="):
            return False
        ruta = self.translate_path(self.path)
        if not os.path.isfile(ruta):
            return False
        tamano = os.path.getsize(ruta)
        tramo = pedido.split("=", 1)[1].split(",", 1)[0].strip()
        try:
            inicio_txt, fin_txt = tramo.split("-", 1)
            if inicio_txt == "":
                cantidad = int(fin_txt)
                inicio = max(0, tamano - cantidad)
                fin = tamano - 1
            else:
                inicio = int(inicio_txt)
                fin = int(fin_txt) if fin_txt else tamano - 1
        except ValueError:
            self.send_error(416, "Range Not Satisfiable")
            return True
        if inicio < 0 or inicio >= tamano or fin < inicio:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{tamano}")
            self.end_headers()
            return True
        fin = min(fin, tamano - 1)
        largo = fin - inicio + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(ruta))
        self.send_header("Content-Range", f"bytes {inicio}-{fin}/{tamano}")
        self.send_header("Content-Length", str(largo))
        self.end_headers()
        if solo_cabeza:
            return True
        try:
            with open(ruta, "rb") as archivo:
                archivo.seek(inicio)
                queda = largo
                while queda:
                    bloque = archivo.read(min(65536, queda))
                    if not bloque:
                        break
                    self.wfile.write(bloque)
                    queda -= len(bloque)
        except (BrokenPipeError, ConnectionResetError):
            pass
        return True


def main():
    puerto = int(os.environ.get("PORT", "8765"))
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    print(f"Sirviendo en http://127.0.0.1:{puerto}", flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    main()
