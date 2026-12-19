from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from censoescolarapi.schemas.paginacao import PaginacaoInfo

Nome = Annotated[str, Field(min_length=1, max_length=255)]
Quantidade = Annotated[int, Field(ge=0)]


class InstituicaoEnsinoCompacto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    no_entidade: Nome
    co_entidade: Annotated[str, Field(min_length=1)]
    co_uf: int
    co_municipio: int
    nu_ano_censo: Quantidade
    qt_mat_bas: Quantidade


class InstituicaoEnsinoBase(BaseModel):
    no_entidade: Nome
    co_entidade: Annotated[str, Field(min_length=1)]
    no_uf: Nome
    sg_uf: Annotated[str, Field(min_length=2, max_length=2)]
    co_uf: int
    no_municipio: Nome
    co_municipio: int
    nu_ano_censo: Quantidade
    qt_mat_bas: Quantidade
    qt_mat_inf: Quantidade
    qt_mat_fund: Quantidade
    qt_mat_med: Quantidade
    qt_mat_prof: Quantidade
    qt_mat_eja: Quantidade
    qt_mat_esp: Quantidade
    # Indicadores de infraestrutura: opcionais. No PUT, os ausentes não são alterados.
    in_internet: bool | None = None
    in_biblioteca: bool | None = None
    in_laboratorio_informatica: bool | None = None
    in_quadra_esportes: bool | None = None
    in_acessibilidade_inexistente: bool | None = None
    in_agua_potavel: bool | None = None
    in_esgoto_inexistente: bool | None = None


class InstituicaoEnsinoEntrada(InstituicaoEnsinoBase):
    """Corpo de POST/PUT. Campos desconhecidos (inclusive id e created) são recusados, como no marshmallow."""
    model_config = ConfigDict(extra="forbid")


class InstituicaoEnsinoSaida(InstituicaoEnsinoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created: datetime | None = None


class InstituicaoEnsinoLista(BaseModel):
    data: list[InstituicaoEnsinoSaida]
    pagination: PaginacaoInfo
