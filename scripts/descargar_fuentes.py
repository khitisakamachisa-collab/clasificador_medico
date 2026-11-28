"""Descarga fuentes woff2 locales para evitar dependencias tipográficas en línea."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "static" / "fonts"
CSS_DIR = ROOT / "static" / "css"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
URL_ICONOS = (
    "https://fonts.googleapis.com/css2?family="
    "Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0"
    "&icon_names=home,history,passkey,help,qr_code_2"
)
URL_TIPOGRAFIA = (
    "https://fonts.googleapis.com/css2?family=DM+Sans:wght@400..700"
    "&family=Manrope:wght@400..800&display=swap"
)
TAMANO_MAXIMO_ICONOS = 600 * 1024


def _descargar(url: str) -> bytes:
    solicitud = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(solicitud, timeout=30) as respuesta:
        if respuesta.status != 200:
            raise RuntimeError(f"Descarga fallida ({respuesta.status}): {url}")
        return respuesta.read()


def _obtener_bloques(css: str) -> list[str]:
    return re.findall(r"@font-face\s*\{([^}]+)\}", css, flags=re.IGNORECASE)


def _extraer_campo(bloque: str, nombre: str) -> str | None:
    coincidencia = re.search(
        rf"{re.escape(nombre)}\s*:\s*([^;]+);",
        bloque,
        flags=re.IGNORECASE,
    )
    return coincidencia.group(1).strip() if coincidencia else None


def _guardar_fuente(url: str, destino: Path) -> None:
    contenido = _descargar(url)
    if not contenido.startswith(b"wOF2"):
        raise RuntimeError(f"El archivo descargado no es una fuente WOFF2: {url}")
    if destino.name == "MaterialSymbolsOutlined.woff2":
        if len(contenido) >= TAMANO_MAXIMO_ICONOS:
            raise RuntimeError("La fuente de iconos supera el límite de 600 KB.")
    destino.write_bytes(contenido)
    print(f"{destino.relative_to(ROOT)}: {len(contenido):,} bytes")


def descargar_iconos() -> None:
    """Guarda el subconjunto de cinco iconos usados por la interfaz."""
    css = _descargar(URL_ICONOS).decode("utf-8")
    bloques = _obtener_bloques(css)
    if len(bloques) != 1:
        raise RuntimeError("Google Fonts no devolvió un único subconjunto de iconos.")
    url = re.search(r"src\s*:\s*url\(([^)]+)\)", bloques[0], re.IGNORECASE)
    if not url or "woff2" not in bloques[0].lower():
        raise RuntimeError("No se encontró una fuente WOFF2 para los iconos.")
    _guardar_fuente(url.group(1).strip("'\""), FONT_DIR / "MaterialSymbolsOutlined.woff2")

    CSS_DIR.mkdir(parents=True, exist_ok=True)
    (CSS_DIR / "material-symbols.css").write_text(
        """@font-face {
  font-family: 'Material Symbols Outlined';
  font-style: normal;
  font-weight: 400;
  font-display: block;
  src: url('../fonts/MaterialSymbolsOutlined.woff2') format('woff2');
}

.material-symbols-outlined {
  font-family: 'Material Symbols Outlined';
  font-weight: normal;
  font-style: normal;
  font-size: 24px;
  line-height: 1;
  letter-spacing: normal;
  text-transform: none;
  display: inline-block;
  white-space: nowrap;
  word-wrap: normal;
  direction: ltr;
  font-feature-settings: 'liga';
  -webkit-font-feature-settings: 'liga';
  -webkit-font-smoothing: antialiased;
  font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
  color: #e3e3e3;
}
""",
        encoding="utf-8",
    )


def descargar_tipografias() -> None:
    """Autoaloja los subconjuntos latinos de DM Sans y Manrope."""
    css = _descargar(URL_TIPOGRAFIA).decode("utf-8")
    reglas = []
    fuentes = {"DM Sans": "DM-Sans", "Manrope": "Manrope"}
    for bloque in _obtener_bloques(css):
        familia = (_extraer_campo(bloque, "font-family") or "").strip("'\"")
        rango = _extraer_campo(bloque, "unicode-range")
        fuente_url = re.search(r"src\s*:\s*url\(([^)]+)\)", bloque, re.IGNORECASE)
        if familia not in fuentes or not rango or not fuente_url:
            continue
        es_latin = "U+0000-00FF" in rango
        es_latin_ext = "U+0100-02BA" in rango
        if not (es_latin or es_latin_ext):
            continue
        subconjunto = "latin" if es_latin else "latin-ext"
        archivo = f"{fuentes[familia]}-{subconjunto}.woff2"
        _guardar_fuente(
            fuente_url.group(1).strip("'\""),
            FONT_DIR / archivo,
        )
        reglas.append(
            "@font-face {\n"
            f"  font-family: '{familia}';\n"
            f"  font-style: {_extraer_campo(bloque, 'font-style') or 'normal'};\n"
            f"  font-weight: {_extraer_campo(bloque, 'font-weight') or '400'};\n"
            "  font-display: swap;\n"
            f"  src: url('../fonts/{archivo}') format('woff2');\n"
            f"  unicode-range: {rango};\n"
            "}\n"
        )
    if not reglas:
        raise RuntimeError("No se encontraron fuentes latinas para DM Sans y Manrope.")

    CSS_DIR.mkdir(parents=True, exist_ok=True)
    (CSS_DIR / "typography.css").write_text(
        "/* Fuentes locales para español y caracteres latinos extendidos. */\n\n"
        + "\n".join(reglas),
        encoding="utf-8",
    )


def main() -> None:
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    CSS_DIR.mkdir(parents=True, exist_ok=True)
    descargar_iconos()
    descargar_tipografias()


if __name__ == "__main__":
    main()
