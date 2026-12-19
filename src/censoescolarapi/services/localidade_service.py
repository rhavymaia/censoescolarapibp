from typing import Annotated

from fastapi import Depends

from censoescolarapi.helpers.database import Database, get_db
from censoescolarapi.helpers.logger import logger
from censoescolarapi.repositories.localidade_repository import LocalidadeRepository
from censoescolarapi.schemas.paginacao import PAGE_DEFAULT, PER_PAGE_DEFAULT
from censoescolarapi.services.excecoes import NaoEncontradoError
from censoescolarapi.services.paginacao import montar_pagina


class LocalidadeService():
    def __init__(self, localidadeRepository: LocalidadeRepository):
        self.localidadeRepository = localidadeRepository

    def get_ufs(self):
        logger.info("Listando as UFs")
        return self.localidadeRepository.getUfs()

    def get_municipios_por_uf(self, co_uf):
        if not self.localidadeRepository.existeUf(co_uf):
            raise NaoEncontradoError(f"UF {co_uf} não encontrada")

        logger.info(f"Listando os municípios da UF {co_uf}")
        return self.localidadeRepository.getMunicipiosPorUf(co_uf)

    def get_municipios(self, page=PAGE_DEFAULT, per_page=PER_PAGE_DEFAULT, co_uf=None):
        local = "todo o país" if co_uf is None else f"UF {co_uf}"
        logger.info(f"Listando os municípios de {local} - página {page} com {per_page} registros")

        offset = (page - 1) * per_page
        itens = self.localidadeRepository.getMunicipios(per_page, offset, co_uf)
        total = self.localidadeRepository.countMunicipios(co_uf)

        return montar_pagina(itens, total, page, per_page)


def get_localidade_service(db: Annotated[Database, Depends(get_db)]) -> LocalidadeService:
    return LocalidadeService(LocalidadeRepository(db))
