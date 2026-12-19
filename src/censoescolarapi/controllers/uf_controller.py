from typing import Annotated

from fastapi import APIRouter, Depends

from censoescolarapi.schemas.localidade import Municipio, Uf
from censoescolarapi.services.localidade_service import LocalidadeService, get_localidade_service

router = APIRouter(prefix="/ufs", tags=["localidades"])

Service = Annotated[LocalidadeService, Depends(get_localidade_service)]


@router.get("", response_model=list[Uf])
def listar(service: Service):
    return service.get_ufs()


@router.get("/{co_uf}/municipio", response_model=list[Municipio],
            responses={404: {"description": "UF não encontrada"}})
def listar_municipios(co_uf: int, service: Service):
    return service.get_municipios_por_uf(co_uf)
