from typing import Annotated

from fastapi import APIRouter, Depends, Query

from censoescolarapi.schemas.indicadores import ResumoMunicipioLista
from censoescolarapi.schemas.paginacao import Paginacao
from censoescolarapi.services.municipio_service import MunicipioService, get_municipio_service

router = APIRouter(prefix="/municipios", tags=["municipios"])


@router.get("/resumo", response_model=ResumoMunicipioLista)
def get_resumo(paginacao: Annotated[Paginacao, Query()],
               service: Annotated[MunicipioService, Depends(get_municipio_service)]):
    return service.get_resumo(paginacao.page, paginacao.per_page)
