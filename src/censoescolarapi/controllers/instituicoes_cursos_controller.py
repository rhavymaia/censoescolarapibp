from typing import Annotated

from fastapi import APIRouter, Depends

from censoescolarapi.schemas.instituicao_curso import InstituicaoCursoSaida
from censoescolarapi.services.instituicao_curso_service import (
    InstituicaoCursoService,
    get_instituicao_curso_service,
)

router = APIRouter(prefix="/instituicoesensino", tags=["instituicoes-cursos"])


@router.get("/{id}/cursos", response_model=list[InstituicaoCursoSaida],
            responses={404: {"description": "Instituição de ensino não encontrada"}})
def get(id: int, service: Annotated[InstituicaoCursoService, Depends(get_instituicao_curso_service)]):
    return service.get_all(id)
