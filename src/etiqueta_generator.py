"""Generación de etiquetas PDF imprimibles con identificador QR compuesto."""

from __future__ import annotations

import base64
from io import BytesIO
import textwrap
import unicodedata
from typing import Any
from urllib.parse import urlencode

import qrcode
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


TAMANO_COMPACTO = (60 * mm, 40 * mm)
TAMANO_GRANDE = (100 * mm, 150 * mm)
QR_PNG_SIZE = 300


def _texto(valor: Any, fallback: str = "-") -> str:
    """Convierte datos opcionales en texto seguro para el PDF."""
    if valor is None:
        return fallback
    texto = str(valor).strip()
    return texto if texto else fallback


def _texto_pdf(valor: Any, fallback: str = "-") -> str:
    """Reduce los textos impresos a ASCII compatible con las fuentes PDF base."""
    texto = _texto(valor, fallback)
    texto = texto.replace("–", "-").replace("—", "-").replace("·", "-")
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")


def _lineas_identificador(
    etiqueta: canvas.Canvas, identificador: str, ancho_maximo: float
) -> tuple[list[str], int]:
    """Ajusta IDs largos en varias líneas y reduce a 5 pt solo si hace falta."""
    segmentos = identificador.split("-")
    lineas = (
        ["-".join(segmentos[:3]), "-".join(segmentos[3:])]
        if len(segmentos) > 2
        else [identificador]
    )
    tamano = 7
    if any(etiqueta.stringWidth(linea, "Courier", tamano) > ancho_maximo for linea in lineas):
        tamano = 5
    if any(etiqueta.stringWidth(linea, "Courier", tamano) > ancho_maximo for linea in lineas):
        ancho_caracteres = max(
            1,
            int(ancho_maximo / etiqueta.stringWidth("0", "Courier", tamano)),
        )
        lineas = textwrap.wrap(
            identificador,
            width=ancho_caracteres,
            break_long_words=True,
            break_on_hyphens=False,
        )
    return lineas, tamano


def construir_url_qr(activo_id: str) -> str:
    """Construye la URL pública del CMMS para un activo."""
    activo = _texto(activo_id)
    if activo == "-":
        raise ValueError("El identificador del activo es obligatorio.")
    return f"https://cmms.tu-hospital.com/ot/nuevo?{urlencode({'activo': activo})}"


def generar_qr_png(url: str, tamano: int = QR_PNG_SIZE) -> bytes:
    """Genera un QR PNG nítido de dimensiones exactas para pantalla e impresión."""
    if not url.strip():
        raise ValueError("La URL del QR no puede estar vacía.")
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    imagen = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    imagen = imagen.resize(
        (tamano, tamano),
        resample=Image.Resampling.NEAREST,
    )
    buffer = BytesIO()
    imagen.save(buffer, format="PNG", optimize=False)
    return buffer.getvalue()


def generar_qr_base64(url: str) -> str:
    """Devuelve el PNG QR codificado en base64, sin prefijo de data URI."""
    return base64.b64encode(generar_qr_png(url)).decode("utf-8")


def _crear_qr(datos_equipo: dict[str, Any]) -> tuple[BytesIO, str]:
    """Crea un QR sin logotipo y devuelve también la URL codificada."""
    activo_id = _texto(datos_equipo.get("activo_id"))
    if activo_id == "-":
        raise ValueError("El identificador del activo es obligatorio.")
    qr_url = construir_url_qr(activo_id)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_url)
    qr.make(fit=True)
    matriz = qr.get_matrix()
    escala = 3
    imagen = Image.new("RGB", (len(matriz[0]) * escala, len(matriz) * escala), "white")
    pixeles = imagen.load()
    for fila, valores in enumerate(matriz):
        for columna, activo in enumerate(valores):
            if activo:
                for y in range(fila * escala, (fila + 1) * escala):
                    for x in range(columna * escala, (columna + 1) * escala):
                        pixeles[x, y] = (0, 0, 0)
    buffer = BytesIO()
    imagen.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer, qr_url


def _dibujar_etiqueta_compacta(
    etiqueta: canvas.Canvas, datos_equipo: dict[str, Any], qr_buffer: BytesIO
) -> None:
    """Dibuja QR de 2 cm y datos mínimos sobre etiqueta de 6 x 4 cm."""
    ancho, alto = TAMANO_COMPACTO
    margen = 3 * mm
    etiqueta.setFillColor(colors.white)
    etiqueta.rect(0, 0, ancho, alto, fill=1, stroke=0)
    etiqueta.setStrokeColor(colors.HexColor("#cbd5e1"))
    etiqueta.setLineWidth(0.35)
    etiqueta.rect(margen, margen, ancho - 2 * margen, alto - 2 * margen, fill=0, stroke=1)

    # El margen silencioso está incluido en el QR para facilitar el escaneo térmico.
    qr_size = 20 * mm
    etiqueta.drawImage(
        ImageReader(qr_buffer),
        (ancho - qr_size) / 2,
        alto - margen - qr_size,
        width=qr_size,
        height=qr_size,
        mask="auto",
    )

    identificador = _texto_pdf(datos_equipo.get("identificador_canonico"))
    ancho_texto = ancho - 2 * margen
    lineas_id, tamano_id = _lineas_identificador(etiqueta, identificador, ancho_texto)
    etiqueta.setFillColor(colors.HexColor("#17233b"))
    etiqueta.setFont("Courier", tamano_id)
    for indice, linea in enumerate(lineas_id):
        etiqueta.drawCentredString(
            ancho / 2,
            13 * mm - indice * (tamano_id * 0.45 * mm),
            linea,
        )

    nombre = _texto_pdf(datos_equipo.get("nombre_equipo"), "")
    if nombre:
        etiqueta.setFont("Helvetica", 6)
        ancho_maximo = ancho - 2 * margen
        while nombre and etiqueta.stringWidth(nombre, "Helvetica", 6) > ancho_maximo:
            nombre = nombre[:-1]
        if nombre:
            etiqueta.drawCentredString(ancho / 2, 4.5 * mm, nombre)


def _dibujar_etiqueta_grande(
    etiqueta: canvas.Canvas,
    datos_equipo: dict[str, Any],
    qr_buffer: BytesIO,
) -> None:
    """Dibuja la etiqueta completa de 10 x 15 cm."""
    ancho, alto = TAMANO_GRANDE
    margen = 8 * mm
    criticidad = datos_equipo.get("criticidad") or {}
    indice = float(criticidad.get("indice") or 0)
    nivel = _texto_pdf(criticidad.get("nivel"), "SIN DATOS").upper()
    if nivel in ("ALTA", "CRITICA", "CRÍTICA") or indice >= 4:
        color_criticidad = colors.HexColor("#c62828")
    elif nivel in ("MEDIA", "MODERADA") or indice >= 2.5:
        color_criticidad = colors.HexColor("#b7791f")
    else:
        color_criticidad = colors.HexColor("#16845b")

    etiqueta.setFillColor(colors.white)
    etiqueta.rect(0, 0, ancho, alto, fill=1, stroke=0)
    etiqueta.setStrokeColor(colors.HexColor("#cbd5e1"))
    etiqueta.setLineWidth(1)
    etiqueta.roundRect(margen, margen, ancho - 2 * margen, alto - 2 * margen, 4 * mm, fill=0, stroke=1)

    etiqueta.setFillColor(colors.HexColor("#2563eb"))
    etiqueta.roundRect(margen + 4 * mm, alto - 24 * mm, 34 * mm, 14 * mm, 3 * mm, fill=1, stroke=0)
    etiqueta.setFillColor(colors.white)
    etiqueta.setFont("Helvetica-Bold", 9)
    etiqueta.drawCentredString(margen + 21 * mm, alto - 18 * mm, "HOSPITAL")

    etiqueta.setFillColor(colors.HexColor("#17233b"))
    etiqueta.setFont("Helvetica-Bold", 12)
    etiqueta.drawRightString(ancho - margen - 4 * mm, alto - 15 * mm, "ACTIVO MEDICO")
    etiqueta.setFont("Helvetica", 8)
    etiqueta.drawRightString(ancho - margen - 4 * mm, alto - 21 * mm, f"Activo: {_texto_pdf(datos_equipo.get('activo_id'))}")

    y = alto - 33 * mm
    etiqueta.setFont("Helvetica-Bold", 12)
    etiqueta.drawString(margen + 4 * mm, y, _texto_pdf(datos_equipo.get("identificador_canonico")))
    y -= 9 * mm

    etiqueta.setFont("Helvetica-Bold", 16)
    etiqueta.drawString(margen + 4 * mm, y, _texto_pdf(datos_equipo.get("nombre_equipo"))[:42])
    y -= 7 * mm
    etiqueta.setFont("Helvetica", 9)
    etiqueta.drawString(
        margen + 4 * mm,
        y,
        f"{_texto_pdf(datos_equipo.get('marca'))}  |  {_texto_pdf(datos_equipo.get('modelo'))}",
    )

    y -= 10 * mm
    etiqueta.setFillColor(colors.HexColor("#eef3f9"))
    etiqueta.roundRect(margen + 4 * mm, y - 24 * mm, ancho - 2 * margen - 8 * mm, 24 * mm, 2 * mm, fill=1, stroke=0)

    etiqueta.setFillColor(colors.HexColor("#526075"))
    etiqueta.setFont("Helvetica-Bold", 8)
    etiqueta.drawString(margen + 8 * mm, y - 7 * mm, "S/N")
    etiqueta.drawString(margen + 42 * mm, y - 7 * mm, "CODIGO EMDN")
    etiqueta.drawString(margen + 76 * mm, y - 7 * mm, "CLASE MDR")
    etiqueta.setFillColor(colors.HexColor("#17233b"))
    etiqueta.setFont("Helvetica", 8)
    etiqueta.drawString(margen + 8 * mm, y - 13 * mm, _texto_pdf(datos_equipo.get("numero_serie")))
    etiqueta.drawString(margen + 42 * mm, y - 13 * mm, _texto_pdf(datos_equipo.get("codigo_emdn")))
    etiqueta.drawString(margen + 76 * mm, y - 13 * mm, _texto_pdf(datos_equipo.get("clase_mdr")))

    etiqueta.setFillColor(colors.HexColor("#526075"))
    etiqueta.setFont("Helvetica-Bold", 8)
    etiqueta.drawString(margen + 8 * mm, y - 19 * mm, "CATEGORIA")
    etiqueta.drawString(margen + 42 * mm, y - 19 * mm, "UBICACION")
    etiqueta.setFillColor(colors.HexColor("#17233b"))
    etiqueta.setFont("Helvetica", 8)
    etiqueta.drawString(margen + 8 * mm, y - 23 * mm, _texto_pdf(datos_equipo.get("categoria_propia")))
    etiqueta.drawString(margen + 42 * mm, y - 23 * mm, _texto_pdf(datos_equipo.get("ubicacion_fisica")))

    y -= 34 * mm
    etiqueta.setFillColor(colors.HexColor("#526075"))
    etiqueta.setFont("Helvetica-Bold", 8)
    etiqueta.drawString(margen + 4 * mm, y, "DESCRIPCION EMDN")
    etiqueta.setFillColor(colors.HexColor("#17233b"))
    etiqueta.setFont("Helvetica", 8)
    etiqueta.drawString(margen + 4 * mm, y - 6 * mm, _texto_pdf(datos_equipo.get("descripcion_emdn"))[:72])

    y -= 16 * mm
    etiqueta.setFillColor(color_criticidad)
    etiqueta.roundRect(margen + 4 * mm, y - 12 * mm, 38 * mm, 12 * mm, 2 * mm, fill=1, stroke=0)
    etiqueta.setFillColor(colors.white)
    etiqueta.setFont("Helvetica-Bold", 9)
    etiqueta.drawCentredString(margen + 23 * mm, y - 7 * mm, f"CRITICIDAD {nivel}  {indice:.1f}")

    etiqueta.setFillColor(colors.HexColor("#17233b"))
    etiqueta.setFont("Helvetica-Bold", 8)
    etiqueta.drawString(margen + 46 * mm, y - 4 * mm, "PROXIMO MANTENIMIENTO")
    etiqueta.setFont("Helvetica", 9)
    etiqueta.drawString(margen + 46 * mm, y - 9 * mm, _texto_pdf(datos_equipo.get("proximo_mantenimiento")))

    qr_size = 58 * mm
    qr_x = ancho - margen - 64 * mm
    qr_y = margen + 8 * mm
    etiqueta.drawImage(
        ImageReader(qr_buffer),
        qr_x,
        qr_y,
        width=qr_size,
        height=qr_size,
        preserveAspectRatio=True,
        mask="auto",
    )
    etiqueta.setFillColor(colors.HexColor("#526075"))
    etiqueta.setFont("Helvetica", 7)
    etiqueta.drawCentredString(qr_x + 29 * mm, qr_y - 4 * mm, "Escanear para abrir orden de trabajo")

    checkbox_x = margen + 4 * mm
    checkbox_y = margen + 11 * mm
    etiqueta.setStrokeColor(colors.HexColor("#526075"))
    etiqueta.rect(checkbox_x, checkbox_y, 4 * mm, 4 * mm, fill=0, stroke=1)
    if bool(datos_equipo.get("compartir_metadatos")):
        etiqueta.setLineWidth(1.4)
        etiqueta.line(checkbox_x + 0.7 * mm, checkbox_y + 1.8 * mm, checkbox_x + 1.7 * mm, checkbox_y + 0.8 * mm)
        etiqueta.line(checkbox_x + 1.7 * mm, checkbox_y + 0.8 * mm, checkbox_x + 3.4 * mm, checkbox_y + 3.1 * mm)
    etiqueta.setFillColor(colors.HexColor("#526075"))
    etiqueta.setFont("Helvetica", 7)
    etiqueta.drawString(checkbox_x + 6 * mm, checkbox_y + 0.7 * mm, "Compartir metadatos anonimizados")


def generar_etiqueta(datos_equipo: dict[str, Any], tamano: str = "grande") -> bytes:
    """Genera un PDF de etiqueta compacta (6 x 4 cm) o completa (10 x 15 cm)."""
    if not isinstance(datos_equipo, dict):
        raise ValueError("Los datos del equipo deben ser un objeto.")

    identificador = _texto(datos_equipo.get("identificador_canonico"))
    if identificador == "-":
        raise ValueError("El identificador canónico es obligatorio.")
    if tamano not in ("compacto", "grande"):
        raise ValueError("El tamaño debe ser 'compacto' o 'grande'.")
    qr_buffer, qr_url = _crear_qr(datos_equipo)

    buffer = BytesIO()
    pagesize = TAMANO_COMPACTO if tamano == "compacto" else TAMANO_GRANDE
    etiqueta = canvas.Canvas(buffer, pagesize=pagesize)
    if tamano == "compacto":
        _dibujar_etiqueta_compacta(etiqueta, datos_equipo, qr_buffer)
    else:
        _dibujar_etiqueta_grande(etiqueta, datos_equipo, qr_buffer)
    etiqueta.setTitle(f"Etiqueta activa {_texto_pdf(datos_equipo.get('activo_id'))}")
    etiqueta.setAuthor("Clasificador de Equipos Medicos EMDN")
    etiqueta.setSubject(qr_url)
    etiqueta.save()
    return buffer.getvalue()
