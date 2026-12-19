from pydantic import BaseModel

from censoescolarapi.schemas.paginacao import Paginacao, PaginacaoInfo


class Uf(BaseModel):
    co_uf: int
    no_uf: str


class Municipio(BaseModel):
    co_municipio: int
    no_municipio: str
    co_uf: int


class ListagemMunicipiosQuery(Paginacao):
    """Filtro opcional pelo código IBGE da UF. Sem ele, lista os municípios de todo o país."""
    co_uf: int | None = None


class MunicipioLista(BaseModel):
    data: list[Municipio]
    pagination: PaginacaoInfo
