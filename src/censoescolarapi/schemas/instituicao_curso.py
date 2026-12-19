from pydantic import BaseModel


class InstituicaoCursoSaida(BaseModel):
    id: int
    co_curso: int
    no_curso: str
    co_area: int | None = None
    no_area: str | None = None
    ano_censo: int
    quantidade_cursos: int | None = None
    quantidade_matriculas: int | None = None
