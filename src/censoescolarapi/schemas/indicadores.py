from pydantic import BaseModel, ConfigDict

from censoescolarapi.schemas.paginacao import Paginacao, PaginacaoInfo


class IndicadoresQuery(BaseModel):
    """Ambos opcionais. Sem co_uf (código IBGE da UF): todo o país. Sem nu_ano_censo: ano mais recente carregado."""
    model_config = ConfigDict(extra="ignore")

    co_uf: int | None = None
    nu_ano_censo: int | None = None


class ResumoMunicipioQuery(Paginacao):
    """Sem nu_ano_censo: ano mais recente carregado."""
    nu_ano_censo: int | None = None


class Indicadores(BaseModel):
    nu_ano_censo: int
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
    nu_ano_censo: int
    data: list[ResumoMunicipio]
    pagination: PaginacaoInfo
