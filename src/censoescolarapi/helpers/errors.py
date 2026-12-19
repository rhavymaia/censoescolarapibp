from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg2 import Error as DatabaseError

from censoescolarapi.helpers.logger import logger
from censoescolarapi.services.excecoes import ConflitoError, NaoEncontradoError

CAMPOS_PAGINACAO = {"page", "per_page"}


def _campos(errors):
    """Converte os erros do Pydantic para o formato do marshmallow: {"campo": ["mensagem", ...]}."""
    campos = {}
    for error in errors:
        loc = [str(parte) for parte in error["loc"][1:]] or [str(error["loc"][0])]
        campos.setdefault(".".join(loc), []).append(error["msg"])
    return campos


async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    origens = {error["loc"][0] for error in errors if error["loc"]}

    # No Flask, /instituicoesensino/<int:id> com id não numérico nem casava com a rota: 404.
    if "path" in origens:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,
                            content={"mensagem": "Recurso não encontrado"})

    campos = _campos(errors)
    if origens == {"query"}:
        erro = "Parâmetros de paginação inválidos" if set(campos) <= CAMPOS_PAGINACAO else "Parâmetros inválidos"
    else:
        erro = "Dados inválidos"
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST,
                        content={"erro": erro, "campos": campos})


async def nao_encontrado_handler(request: Request, exc: NaoEncontradoError):
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"mensagem": str(exc)})


async def conflito_handler(request: Request, exc: ConflitoError):
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"mensagem": str(exc)})


async def database_error_handler(request: Request, exc: DatabaseError):
    logger.error(f"Erro de banco em {request.method} {request.url.path}: {exc}")
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        content={"mensagem": "Problema ao estabelecer a conexão"})


def register_error_handlers(app: FastAPI):
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(DatabaseError, database_error_handler)
    app.add_exception_handler(NaoEncontradoError, nao_encontrado_handler)
    app.add_exception_handler(ConflitoError, conflito_handler)
