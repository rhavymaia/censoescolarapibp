from typing import Annotated

from fastapi import APIRouter, Depends, Query

from censoescolarapi.schemas.indicadores import ResumoMunicipioLista, ResumoMunicipioQuery
from censoescolarapi.schemas.localidade import ListagemMunicipiosQuery, MunicipioLista
from censoescolarapi.services.localidade_service import LocalidadeService, get_localidade_service
from censoescolarapi.services.municipio_service import MunicipioService, get_municipio_service

router = APIRouter(prefix="/municipios", tags=["municipios"])


@router.get("", response_model=MunicipioLista)
def listar(params: Annotated[ListagemMunicipiosQuery, Query()],
           service: Annotated[LocalidadeService, Depends(get_localidade_service)]):
    return service.get_municipios(params.page, params.per_page, params.co_uf)


@router.get("/resumo", response_model=ResumoMunicipioLista,
            responses={404: {"description": "Ano do censo não encontrado"}})
def get_resumo(paginacao: Annotated[ResumoMunicipioQuery, Query()],
               service: Annotated[MunicipioService, Depends(get_municipio_service)]):
    return service.get_resumo(paginacao.page, paginacao.per_page, paginacao.nu_ano_censo)
