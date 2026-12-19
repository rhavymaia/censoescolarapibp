from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class StatusTarefa(str, Enum):
    PENDENTE = "pendente"
    PROCESSANDO = "processando"
    CONCLUIDA = "concluida"
    ERRO = "erro"


class ErroTarefa(BaseModel):
    status_code: int
    mensagem: str


class LinksTarefa(BaseModel):
    status: str
    resultado: str


class TarefaIndicadores(BaseModel):
    task_id: str
    status: StatusTarefa
    parametros: dict
    criada_em: datetime
    iniciada_em: datetime | None = None
    concluida_em: datetime | None = None
    erro: ErroTarefa | None = None
    links: LinksTarefa
