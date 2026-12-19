"""Armazenamento das tarefas assíncronas, em memória.

Limites (exemplo didático):
    - Só funciona com 1 processo do Uvicorn (padrão do `fastapi dev`/`fastapi run`). Com --workers > 1,
      cada processo tem o próprio dicionário e o status de uma tarefa pode não ser encontrado.
    - Reiniciar o servidor (inclusive o reload do `fastapi dev`) apaga as tarefas.
Em produção, o estado iria para o banco (ou Redis) e o processamento para uma fila com workers.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from censoescolarapi.schemas.tarefa import StatusTarefa

# Tarefas concluídas (ou com erro) são descartadas depois deste tempo.
TEMPO_RETENCAO = timedelta(minutes=10)


def agora():
    return datetime.now(timezone.utc)


class TarefaStore:
    """Todas as alterações acontecem no loop de eventos (código async), então não há concorrência entre threads."""

    def __init__(self):
        self._tarefas: dict[str, dict] = {}

    def criar(self, parametros: dict) -> dict:
        self._limpar_antigas()
        task_id = uuid4().hex
        self._tarefas[task_id] = {
            "task_id": task_id,
            "status": StatusTarefa.PENDENTE,
            "parametros": parametros,
            "criada_em": agora(),
            "iniciada_em": None,
            "concluida_em": None,
            "erro": None,
            "resultado": None,
        }
        return self._tarefas[task_id]

    def obter(self, task_id: str) -> dict | None:
        return self._tarefas.get(task_id)

    def iniciar(self, task_id: str):
        self._tarefas[task_id] |= {"status": StatusTarefa.PROCESSANDO, "iniciada_em": agora()}

    def concluir(self, task_id: str, resultado: dict):
        self._tarefas[task_id] |= {"status": StatusTarefa.CONCLUIDA, "concluida_em": agora(), "resultado": resultado}

    def falhar(self, task_id: str, status_code: int, mensagem: str):
        self._tarefas[task_id] |= {
            "status": StatusTarefa.ERRO,
            "concluida_em": agora(),
            "erro": {"status_code": status_code, "mensagem": mensagem},
        }

    def _limpar_antigas(self):
        limite = agora() - TEMPO_RETENCAO
        antigas = [tid for tid, t in self._tarefas.items() if t["concluida_em"] and t["concluida_em"] < limite]
        for task_id in antigas:
            del self._tarefas[task_id]


tarefas_indicadores = TarefaStore()
