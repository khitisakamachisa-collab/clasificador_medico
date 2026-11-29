# Integración CMMS ↔ Clasificador de Equipos Médicos

## 1. Arquitectura General

┌─────────────────────────────────────────────────────────────┐
│ CMMS (cmmsbioai) - Django + Vue.js │
│ - Gestión de activos │
│ - Órdenes de trabajo │
│ - Inventario │
└────────────────────┬────────────────────────────────────────┘
│ HTTP/REST
▼
┌─────────────────────────────────────────────────────────────┐
│ Clasificador (FastAPI) │
│ - Clasificación EMDN │
│ - Cálculo de criticidad │
│ - Generación de QR │
└─────────────────────────────────────────────────────────────┘


## 2. Flujo de Integración

### 2.1 Registro de equipo nuevo en CMMS

1. Usuario registra equipo en CMMS (nombre, marca, modelo, S/N)
2. CMMS consulta API del Clasificador: `POST /api/v1/clasificar`
3. Clasificador devuelve: código EMDN, categoría, criticidad
4. CMMS guarda estos datos en su base de datos
5. CMMS genera QR con URL: `http://clasificador.local/?activo={id}`

### 2.2 Escaneo de QR desde móvil

1. Técnico escanea QR en equipo físico
2. QR apunta a: `http://cmms.local/ot/nuevo?activo={id}`
3. CMMS abre formulario de OT con equipo pre-cargado
4. Técnico reporta falla

## 3. Especificación de API

### 3.1 Endpoint de clasificación

POST /api/v1/clasificar
Content-Type: application/json
{
"nombre_equipo": "Monitor de signos vitales",
"marca": "Mindray",
"modelo": "BeneVision N22",
"ubicacion": "UCI"
}
Response 200:
{
"codigo_emdn": "Z12030202",
"descripcion_emdn": "MULTI-PARAMETER PATIENT MONITORS",
"categoria_propia": "MON-01",
"clase_mdr": "IIb",
"criticidad": {
"indice": 4.2,
"nivel": "ALTA"
},
"confianza": 0.85,
"requiere_desambiguacion": false
}


### 3.2 Endpoint de búsqueda EMDN

GET /api/v1/buscar?q={texto}&limit=10
Response 200:
[
{
"codigo_emdn": "Z12030202",
"termino_emdn": "MULTI-PARAMETER PATIENT MONITORS",
"categoria_propia": "MON-01",
"clase_mdr": "IIb",
"similitud": 0.95
}
]


### 3.3 Endpoint de generación de etiqueta


GET /api/v1/etiqueta?identificador={canonico}&tamano=compacto
Response: application/pdf (etiqueta 6x4 cm con QR)


## 4. Parámetros URL para integración visual

El Clasificador acepta parámetros URL para integrarse visualmente con el CMMS:

| Parámetro | Descripción | Ejemplo |
|-----------|-------------|---------|
| `theme` | Tema visual a aplicar | `?theme=nordic` |
| `activo` | ID de activo pre-cargado | `?activo=BIO-2026-0456` |
| `kiosco` | Activar modo Kiosco (1/0) | `?kiosco=1` |
| `redirect_url` | URL para volver al CMMS | `?redirect_url=http://cmms.local` |

### Ejemplo de integración completa:


http://clasificador.local/?theme=nordic&activo=BIO-2026-0456&kiosco=1&redirect_url=http://cmms.local/equipos/456


Esto abre el Clasificador en:
- Tema Nordic (coherente con CMMS)
- Activo pre-cargado
- Modo Kiosco (UI minimalista)
- Botón "Volver" apunta al CMMS

## 5. Implementación en Django (cmmsbioai)

### 5.1 Configuración en settings.py

```python
CLASIFICADOR_API_URL = "http://localhost:8000/api/v1"
CLASIFICADOR_WEB_URL = "http://localhost:3000"

### 5.2 Servicio de clasificación

import requests

class ClasificadorService:
    @staticmethod
    def clasificar_equipo(nombre, marca, modelo, ubicacion):
        response = requests.post(
            f"{settings.CLASIFICADOR_API_URL}/clasificar",
            json={
                "nombre_equipo": nombre,
                "marca": marca,
                "modelo": modelo,
                "ubicacion": ubicacion
            }
        )
        return response.json()
		
### 5.3 Generación de URL de QR

def generar_qr_url(activo_id):
    params = {
        'theme': 'nordic',  # O el tema seleccionado en CMMS
        'activo': activo_id,
        'kiosco': 1,
        'redirect_url': f"http://cmms.local/equipos/{activo_id}"
    }
    return f"{settings.CLASIFICADOR_WEB_URL}/?{urlencode(params)}"
	
## 6. Seguridad
### 6.1 Autenticación
El Clasificador debe validar que las peticiones vienen del CMMS:

# En api/main.py
from fastapi import Depends, HTTPException

async def verificar_origen(request: Request):
    origen = request.headers.get("X-CMMS-Token")
    if origen != settings.CMMS_TOKEN:
        raise HTTPException(status_code=403, detail="Origen no autorizado")
		
### 6.2 CORS
Configurar CORS en FastAPI para aceptar peticiones del CMMS:

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://cmms.local", "http://localhost:8080"],
    allow_methods=["*"],
    allow_headers=["*"],
)

## 7. Plan de Implementación
Fase 1: Integración básica (1-2 semanas)
Configurar CORS en Clasificador
Implementar servicio de clasificación en Django
Guardar código EMDN y criticidad en modelo de Equipo
Fase 2: QR y etiquetado (1 semana)
Generar QR en CMMS con URL del Clasificador
Imprimir etiquetas desde CMMS
Fase 3: UX integrada (1 semana)
Pasar tema seleccionado en CMMS al Clasificador
Modo Kiosco para técnicos en campo
Botón "Volver al CMMS" en Clasificador

## 8. Consideraciones para Bolivia
Conectividad intermitente: El Clasificador opera 100% offline
Multi-tenant: Cada hospital puede tener su propia instancia
Códigos locales: El sistema acepta códigos internos del hospital sin depender de ellos
Documento creado: 2026-11-30
Versión: 1.0






