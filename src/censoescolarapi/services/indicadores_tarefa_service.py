import asyncio

from fastapi.concurrency import run_in_threadpool
from psycopg2 import Error as DatabaseError

from censoescolarapi.helpers.config import INDICADORES_ATRASO_SEGUNDOS
from censoescolarapi.helpers.database import Database
from censoescolarapi.helpers.logger import logger
from censoescolarapi.repositories.instituicao_ensino_repository import InstituicaoEnsinoRepository
from censoescolarapi.repositories.localidade_repository import LocalidadeRepository
from censoescolarapi.services.excecoes import NaoEncontradoError
from censoescolarapi.services.instituicao_ensino_service import InstituicaoEnsinoService
from censoescolarapi.services.tarefas import tarefas_indicadores


def calcular_indicadores(co_uf, nu_ano_censo):
    """Mesmo cálculo do endpoint síncrono, com conexão própria.

    A tarefa roda depois que a resposta 202 já foi enviada, quando a conexão da requisição
    (dependência get_db) já foi fechada.
    """
    db = Database()
    try:
        service = InstituicaoEnsinoService(InstituicaoEnsinoRepository(db), LocalidadeRepository(db))
        return service.get_indicadores(co_uf, nu_ano_censo)
    finally:
        db.close()


async def processar_tarefa_indicadores(task_id: str):
    """Executada pelo BackgroundTasks, no loop de eventos, depois do envio da resposta."""
    parametros = tarefas_indicadores.obter(task_id)["parametros"]
    tarefas_indicadores.iniciar(task_id)
    logger.info(f"Tarefa {task_id}: calculando indicadores {parametros}")

    try:
        if INDICADORES_ATRASO_SEGUNDOS > 0:
            await asyncio.sleep(INDICADORES_ATRASO_SEGUNDOS)  # só para demonstração; não bloqueia o servidor

        # psycopg2 é síncrono: a consulta vai para uma thread, e o servidor segue atendendo (inclusive o /status).
        resultado = await run_in_threadpool(calcular_indicadores, parametros["co_uf"], parametros["nu_ano_censo"])
    except NaoEncontradoError as erro:
        tarefas_indicadores.falhar(task_id, 404, str(erro))
    except DatabaseError as erro:
        logger.error(f"Tarefa {task_id}: erro de banco: {erro}")
        tarefas_indicadores.falhar(task_id, 500, "Problema ao estabelecer a conexão")
    except Exception:
        logger.exception(f"Tarefa {task_id}: erro inesperado")
        tarefas_indicadores.falhar(task_id, 500, "Erro interno ao calcular os indicadores")
    else:
        tarefas_indicadores.concluir(task_id, resultado)
        logger.info(f"Tarefa {task_id}: concluída")
