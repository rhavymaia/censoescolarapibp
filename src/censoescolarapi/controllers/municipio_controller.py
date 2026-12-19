from typing import Annotated

from fastapi import APIRouter, Depends, Query

from censoescolarapi.schemas.indicadores import ResumoMunicipioLista, ResumoMunicipioQuery
from censoescolarapi.services.municipio_service import MunicipioService, get_municipio_service

router = APIRouter(prefix="/municipios", tags=["municipios"])


@router.get("/resumo", response_model=ResumoMunicipioLista,
            responses={404: {"description": "Ano do censo não encontrado"}})
def get_resumo(paginacao: Annotated[ResumoMunicipioQuery, Query()],
               service: Annotated[MunicipioService, Depends(get_municipio_service)]):
    return service.get_resumo(paginacao.page, paginacao.per_page, paginacao.nu_ano_censo)
