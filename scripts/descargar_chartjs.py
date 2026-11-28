"""Descarga la versión fijada de Chart.js para uso local sin conexión."""

from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
VERSION = "4.4.7"
URL = f"https://cdn.jsdelivr.net/npm/chart.js@{VERSION}/dist/chart.umd.min.js"
DESTINO = ROOT / "static" / "js" / "chart.min.js"
TAMANO_MAXIMO = 250 * 1024
USER_AGENT = "ClasificadorMedico-asset-downloader/1.0"


def main() -> None:
    solicitud = Request(URL, headers={"User-Agent": USER_AGENT})
    with urlopen(solicitud, timeout=30) as respuesta:
        if respuesta.status != 200:
            raise RuntimeError(f"Descarga de Chart.js fallida: HTTP {respuesta.status}")
        contenido = respuesta.read()

    if len(contenido) >= TAMANO_MAXIMO:
        raise RuntimeError("Chart.js supera el límite de 250 KB.")
    if f"Chart.js v{VERSION}".encode("ascii") not in contenido[:512]:
        raise RuntimeError("La descarga no coincide con la versión esperada de Chart.js.")

    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_bytes(contenido)
    print(f"{DESTINO.relative_to(ROOT)}: {len(contenido):,} bytes (Chart.js {VERSION})")


if __name__ == "__main__":
    main()
