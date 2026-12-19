from pydantic import BaseModel, ConfigDict, Field

PAGE_DEFAULT = 1
PER_PAGE_DEFAULT = 10
PER_PAGE_MAX = 100


class Paginacao(BaseModel):
    """Parâmetros de query da listagem. Parâmetros desconhecidos são ignorados (como o EXCLUDE do marshmallow)."""
    model_config = ConfigDict(extra="ignore")

    page: int = Field(default=PAGE_DEFAULT, ge=1)
    per_page: int = Field(default=PER_PAGE_DEFAULT, ge=1, le=PER_PAGE_MAX)


class ListagemInstituicoesQuery(Paginacao):
    """Filtro opcional por ano do censo. Sem ele, lista todos os anos."""
    nu_ano_censo: int | None = None


class PaginacaoInfo(BaseModel):
    page: int
    per_page: int
    total: int
    total_pages: int
