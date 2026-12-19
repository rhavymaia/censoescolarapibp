from typing import Annotated

from fastapi import Depends

from censoescolarapi.helpers.database import Database, get_db
from censoescolarapi.helpers.logger import logger
from censoescolarapi.repositories.instituicao_ensino_repository import InstituicaoEnsinoRepository
from censoescolarapi.repositories.localidade_repository import LocalidadeRepository
from censoescolarapi.schemas.paginacao import PAGE_DEFAULT, PER_PAGE_DEFAULT
from censoescolarapi.services.ano_censo import resolver_ano
from censoescolarapi.services.paginacao import montar_pagina


class MunicipioService():
    def __init__(self, localidadeRepository: LocalidadeRepository,
                 instituicaoEnsinoRepository: InstituicaoEnsinoRepository):
        self.localidadeRepository = localidadeRepository
        self.instituicaoEnsinoRepository = instituicaoEnsinoRepository

    def get_resumo(self, page=PAGE_DEFAULT, per_page=PER_PAGE_DEFAULT, nu_ano_censo=None):
        ano = resolver_ano(self.instituicaoEnsinoRepository, nu_ano_censo)
        
        logger.info(f"Resumo dos municípios em {ano} - página {page} com {per_page} registros")
        
        offset = (page - 1) * per_page
        
        itens = self.localidadeRepository.getResumoMunicipios(ano, per_page, offset)
        total = self.localidadeRepository.countMunicipios()
        
        return {"nu_ano_censo": ano, **montar_pagina(itens, total, page, per_page)}


def get_municipio_service(db: Annotated[Database, Depends(get_db)]) -> MunicipioService:
    return MunicipioService(LocalidadeRepository(db), InstituicaoEnsinoRepository(db))
