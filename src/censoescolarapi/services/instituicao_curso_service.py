from typing import Annotated

from fastapi import Depends

from censoescolarapi.helpers.database import Database, get_db
from censoescolarapi.helpers.logger import logger
from censoescolarapi.repositories.instituicao_curso_repository import InstituicaoCursoRepository
from censoescolarapi.repositories.instituicao_ensino_repository import InstituicaoEnsinoRepository
from censoescolarapi.services.excecoes import NaoEncontradoError


class InstituicaoCursoService():
    def __init__(self, instituicaoEnsinoRepository: InstituicaoEnsinoRepository,
                 instituicaoCursoRepository: InstituicaoCursoRepository):
        self.instituicaoEnsinoRepository = instituicaoEnsinoRepository
        self.instituicaoCursoRepository = instituicaoCursoRepository

    def get_all(self, instituicao_id):
        if self.instituicaoEnsinoRepository.getInstituicao(instituicao_id) is None:
            raise NaoEncontradoError("Instituição de ensino não encontrada")
        logger.info(f"Listando cursos da instituição {instituicao_id}")
        return self.instituicaoCursoRepository.getCursosByInstituicao(instituicao_id)


def get_instituicao_curso_service(db: Annotated[Database, Depends(get_db)]) -> InstituicaoCursoService:
    return InstituicaoCursoService(InstituicaoEnsinoRepository(db), InstituicaoCursoRepository(db))
