from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import JSONResponse

from censoescolarapi.helpers.logger import logger
from censoescolarapi.schemas.instituicao_ensino import (
    InstituicaoEnsinoEntrada,
    InstituicaoEnsinoLista,
    InstituicaoEnsinoSaida,
)
from censoescolarapi.schemas.paginacao import ListagemInstituicoesQuery
from censoescolarapi.services.instituicao_ensino_service import (
    InstituicaoEnsinoService,
    get_instituicao_ensino_service,
)

router = APIRouter(prefix="/instituicoesensino", tags=["instituicoes-ensino"])

Service = Annotated[InstituicaoEnsinoService, Depends(get_instituicao_ensino_service)]

NAO_ENCONTRADA = {"mensagem": "Instituição de ensino não encontrada"}

def nao_encontrada():
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content=NAO_ENCONTRADA)

@router.get("", response_model=InstituicaoEnsinoLista)
def listar(paginacao: Annotated[ListagemInstituicoesQuery, Query()], service: Service):
    page = paginacao.page
    per_page = paginacao.per_page
    logger.info(f"Listando as Instituições de Ensino - página {page} com {per_page} registros")

    resultado = service.get_all(page, per_page, paginacao.nu_ano_censo)

    logger.info("Finalizando o processamento da Listagem")
    return resultado


@router.post("", response_model=InstituicaoEnsinoSaida, status_code=status.HTTP_201_CREATED,
             responses={409: {"description": "Instituição já cadastrada para o ano informado"}})
def criar(instituicao: InstituicaoEnsinoEntrada, service: Service):
    return service.create(instituicao.model_dump())


@router.get("/{id}", response_model=InstituicaoEnsinoSaida, responses={404: {"description": "Instituição de ensino não encontrada"}})
def buscar(id: int, service: Service):
    instituicao = service.get_by_id(id)

    if instituicao is None:
        return nao_encontrada()

    return instituicao


@router.put("/{id}", response_model=InstituicaoEnsinoSaida,
            responses={404: {"description": "Instituição de ensino não encontrada"}, 409: {"description": "Instituição já cadastrada para o ano informado"}})
def atualizar(id: int, instituicao: InstituicaoEnsinoEntrada, service: Service):
    atualizada = service.update(id, instituicao.model_dump(exclude_unset=True))

    if atualizada is None:
        return nao_encontrada()

    return atualizada


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, responses={404: {"description": "Instituição de ensino não encontrada"}})
def remover(id: int, service: Service):
    removida = service.delete(id)

    if not removida:
        return nao_encontrada()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
