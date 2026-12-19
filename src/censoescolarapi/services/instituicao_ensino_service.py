from typing import Annotated

from fastapi import Depends

from censoescolarapi.helpers.database import Database, get_db
from censoescolarapi.helpers.logger import logger
from censoescolarapi.repositories.instituicao_ensino_repository import InstituicaoEnsinoRepository
from censoescolarapi.repositories.localidade_repository import LocalidadeRepository
from censoescolarapi.schemas.paginacao import PAGE_DEFAULT, PER_PAGE_DEFAULT
from censoescolarapi.services.ano_censo import resolver_ano
from censoescolarapi.services.excecoes import NaoEncontradoError
from censoescolarapi.services.paginacao import montar_pagina


class InstituicaoEnsinoService():
    def __init__(self, instituicaoEnsinoRepository: InstituicaoEnsinoRepository,
                 localidadeRepository: LocalidadeRepository):
        self.instituicaoEnsinoRepository = instituicaoEnsinoRepository
        self.localidadeRepository = localidadeRepository

    def get_all(self, page=PAGE_DEFAULT, per_page=PER_PAGE_DEFAULT, nu_ano_censo=None):
        offset = (page - 1) * per_page
        itens = self.instituicaoEnsinoRepository.getInstituicoes(per_page, offset, nu_ano_censo)
        total = self.instituicaoEnsinoRepository.countInstituicoes(nu_ano_censo)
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

    def get_indicadores(self, co_uf=None, nu_ano_censo=None):
        if co_uf is not None and not self.localidadeRepository.existeUf(co_uf):
            raise NaoEncontradoError(f"UF {co_uf} não encontrada")

        ano = resolver_ano(self.instituicaoEnsinoRepository, nu_ano_censo)
        local = "todo o país" if co_uf is None else f"UF {co_uf}"
        logger.info(f"Calculando indicadores de infraestrutura de {local} em {ano}")

        indicadores = self.instituicaoEnsinoRepository.getIndicadores(ano, co_uf)
        return {"nu_ano_censo": ano, **indicadores}


def get_instituicao_ensino_service(db: Annotated[Database, Depends(get_db)]) -> InstituicaoEnsinoService:
    return InstituicaoEnsinoService(InstituicaoEnsinoRepository(db), LocalidadeRepository(db))
