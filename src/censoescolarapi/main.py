from fastapi import FastAPI

from censoescolarapi.controllers import (
    index_controller,
    indicadores_controller,
    instituicao_ensino_controller,
    instituicoes_cursos_controller,
    municipio_controller,
)
from censoescolarapi.helpers.errors import register_error_handlers

app = FastAPI(title="Censo Escolar API", version="0.0.1")

register_error_handlers(app)

app.include_router(index_controller.router, prefix="/v1")
app.include_router(indicadores_controller.router, prefix="/v1")
app.include_router(instituicao_ensino_controller.router, prefix="/v1")
app.include_router(instituicoes_cursos_controller.router, prefix="/v1")
app.include_router(municipio_controller.router, prefix="/v1")
