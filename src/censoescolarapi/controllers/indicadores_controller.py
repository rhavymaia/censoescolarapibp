from typing import Annotated

from fastapi import APIRouter, Depends, Query

from censoescolarapi.schemas.indicadores import Indicadores, IndicadoresQuery
from censoescolarapi.services.instituicao_ensino_service import (
    InstituicaoEnsinoService,
    get_instituicao_ensino_service,
)


router = APIRouter(prefix="/instituicoesensino", tags=["indicadores"])


@router.get("/indicadores", response_model=Indicadores,
            responses={404: {"description": "UF ou ano do censo não encontrado"}})
def get(params: Annotated[IndicadoresQuery, Query()],
        service: Annotated[InstituicaoEnsinoService, Depends(get_instituicao_ensino_service)]):
    return service.get_indicadores(params.co_uf, params.nu_ano_censo)
