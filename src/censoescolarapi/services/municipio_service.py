from typing import Annotated

from fastapi import Depends

from censoescolarapi.helpers.database import Database, get_db
from censoescolarapi.helpers.logger import logger
from censoescolarapi.repositories.localidade_repository import LocalidadeRepository
from censoescolarapi.schemas.paginacao import PAGE_DEFAULT, PER_PAGE_DEFAULT
from censoescolarapi.services.paginacao import montar_pagina


class MunicipioService():
    def __init__(self, localidadeRepository: LocalidadeRepository):
        self.localidadeRepository = localidadeRepository

    def get_resumo(self, page=PAGE_DEFAULT, per_page=PER_PAGE_DEFAULT):
        logger.info(f"Resumo dos municípios - página {page} com {per_page} registros")
        offset = (page - 1) * per_page
        itens = self.localidadeRepository.getResumoMunicipios(per_page, offset)
        total = self.localidadeRepository.countMunicipios()
        return montar_pagina(itens, total, page, per_page)


def get_municipio_service(db: Annotated[Database, Depends(get_db)]) -> MunicipioService:
    return MunicipioService(LocalidadeRepository(db))
