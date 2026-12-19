from typing import Annotated

from fastapi import Depends

from censoescolarapi.helpers.database import Database, get_db
from censoescolarapi.helpers.logger import logger
from censoescolarapi.repositories.instituicao_ensino_repository import InstituicaoEnsinoRepository
from censoescolarapi.repositories.localidade_repository import LocalidadeRepository
from censoescolarapi.schemas.paginacao import PAGE_DEFAULT, PER_PAGE_DEFAULT
from censoescolarapi.services.excecoes import NaoEncontradoError
from censoescolarapi.services.paginacao import montar_pagina


class InstituicaoEnsinoService():
    def __init__(self, instituicaoEnsinoRepository: InstituicaoEnsinoRepository,
                 localidadeRepository: LocalidadeRepository):
        self.instituicaoEnsinoRepository = instituicaoEnsinoRepository
        self.localidadeRepository = localidadeRepository

    def get_all(self, page=PAGE_DEFAULT, per_page=PER_PAGE_DEFAULT):
        offset = (page - 1) * per_page
        itens = self.instituicaoEnsinoRepository.getInstituicoes(per_page, offset)
        total = self.instituicaoEnsinoRepository.countInstituicoes()
        return montar_pagina(itens, total, page, per_page)

    def get_by_id(self, id):
        return self.instituicaoEnsinoRepository.getInstituicao(id)

    def create(self, data):
        return self.instituicaoEnsinoRepository.inserirInstituicao(data)

    def update(self, id, data):
        instituicao = self.get_by_id(id)
        if instituicao is None:
            return None
        return self.instituicaoEnsinoRepository.atualizarInstituicao(id, data)

    def delete(self, id):
        instituicao = self.get_by_id(id)
        if instituicao is None:
            return False
        return self.instituicaoEnsinoRepository.softDeleteInstituicao(id)

    def get_indicadores(self, co_uf=None):
        if co_uf is None:
            logger.info("Calculando indicadores de infraestrutura de todo o país")
        else:
            if not self.localidadeRepository.existeUf(co_uf):
                raise NaoEncontradoError(f"UF {co_uf} não encontrada")
            logger.info(f"Calculando indicadores de infraestrutura da UF {co_uf}")
        return self.instituicaoEnsinoRepository.getIndicadores(co_uf)


def get_instituicao_ensino_service(db: Annotated[Database, Depends(get_db)]) -> InstituicaoEnsinoService:
    return InstituicaoEnsinoService(InstituicaoEnsinoRepository(db), LocalidadeRepository(db))
