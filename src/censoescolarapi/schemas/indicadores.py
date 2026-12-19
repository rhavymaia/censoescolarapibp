from pydantic import BaseModel, ConfigDict

from censoescolarapi.schemas.paginacao import PaginacaoInfo


class IndicadoresQuery(BaseModel):
    """co_uf (código IBGE da UF) é opcional: sem ele, os indicadores são de todo o país."""
    model_config = ConfigDict(extra="ignore")

    co_uf: int | None = None


class Indicadores(BaseModel):
    qt_instituicao_ensino: int
    qt_internet: int
    qt_biblioteca: int
    qt_lab_informatica: int
    qt_quadra_esportes: int
    qt_acessibilidade: int
    qt_agua_potavel: int
    qt_esgoto: int


class ResumoMunicipio(BaseModel):
    co_municipio: int
    no_municipio: str
    co_uf: int
    no_uf: str
    qt_instituicao_ensino: int
    qt_matricula: int


class ResumoMunicipioLista(BaseModel):
    data: list[ResumoMunicipio]
    pagination: PaginacaoInfo
