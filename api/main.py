from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .routes import build_emdn_search_index, router
from src.config import Config
from src.criticality import cargar_criticidad_defaults
from src.criticality_store import inicializar_criticidad
from src.emdn_importer import load_emdn_database

logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if abs(sum(Config.CRITICALITY_WEIGHTS.values()) - 1.0) > 0.001:
        raise ValueError("Los pesos de criticidad deben sumar 1.00 (tolerancia 0.001).")
    cargar_criticidad_defaults()
    inicializar_criticidad()
    app.state.emdn_database = load_emdn_database()
    search_database = app.state.emdn_database
    search_database_path = Config.PROCESSED_DIR / "emdn_database.json"
    if search_database_path.is_file():
        with search_database_path.open("r", encoding="utf-8") as file:
            search_database = json.load(file)
        if not isinstance(search_database, dict) or not isinstance(
            search_database.get("flat"), dict
        ):
            raise ValueError("El catálogo EMDN procesado tiene una estructura inválida.")
    app.state.emdn_search_index = build_emdn_search_index(search_database)
    yield


app = FastAPI(title="Clasificador médico", version="1.2.0", lifespan=lifespan)
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(Config.CORS_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization", "X-Admin-Key", "X-Admin-User"],
)
app.include_router(router, prefix="/api/v1")

_rate_windows: dict[str, tuple[float, int]] = {}
_rate_lock = Lock()
_last_rate_cleanup = 0.0


@app.middleware("http")
async def enforce_rate_limit(request: Request, call_next):
    global _last_rate_cleanup

    now = monotonic()
    client_ip = request.client.host if request.client else "unknown"
    with _rate_lock:
        if now - _last_rate_cleanup >= Config.RATE_LIMIT_WINDOW_SECONDS:
            _rate_windows.clear()
            _last_rate_cleanup = now

        window_start, count = _rate_windows.get(client_ip, (now, 0))
        if now - window_start >= Config.RATE_LIMIT_WINDOW_SECONDS:
            window_start, count = now, 0
        if count >= Config.RATE_LIMIT_REQUESTS:
            retry_after = max(
                1, int(Config.RATE_LIMIT_WINDOW_SECONDS - (now - window_start))
            )
            return JSONResponse(
                status_code=429,
                content={"detail": "Límite de solicitudes excedido; inténtalo más tarde."},
                headers={"Retry-After": str(retry_after)},
            )
        count += 1
        _rate_windows[client_ip] = (window_start, count)

    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(Config.RATE_LIMIT_REQUESTS)
    response.headers["X-RateLimit-Remaining"] = str(max(0, Config.RATE_LIMIT_REQUESTS - count))
    return response


@app.exception_handler(RequestValidationError)
async def request_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    status_code = (
        422
        if request.url.path.startswith("/api/v1/criticidad/")
        else 400
    )
    return JSONResponse(
        status_code=status_code,
        content={
            "detail": "Solicitud inválida.",
            "errores": jsonable_encoder(exc.errors()),
        },
    )


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")
