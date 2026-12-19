from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from censoescolarapi.controllers import (
    index_controller,
    indicadores_controller,
    instituicao_ensino_controller,
    instituicoes_cursos_controller,
    municipio_controller,
    uf_controller,
)

from censoescolarapi.controllers import indicadores_polling_controller
from censoescolarapi.helpers.config import CORS_ORIGINS
from censoescolarapi.helpers.errors import register_error_handlers

app = FastAPI(title="Censo Escolar API", version="0.0.1")

# Permite chamadas do navegador a partir de outras origens (ex.: app React em http://localhost:5173).
# expose_headers: deixa o JavaScript ler o Location do 202 do polling.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Location"],
)

register_error_handlers(app)

app.include_router(index_controller.router, prefix="/v1")
app.include_router(indicadores_controller.router, prefix="/v1")
app.include_router(indicadores_polling_controller.router, prefix="/v2")
app.include_router(instituicao_ensino_controller.router, prefix="/v1")
app.include_router(instituicoes_cursos_controller.router, prefix="/v1")
app.include_router(municipio_controller.router, prefix="/v1")
app.include_router(uf_controller.router, prefix="/v1")
