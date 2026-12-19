from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response, status
from fastapi.responses import JSONResponse

from censoescolarapi.schemas.indicadores import Indicadores, IndicadoresQuery
from censoescolarapi.schemas.tarefa import StatusTarefa, TarefaIndicadores
from censoescolarapi.services.excecoes import NaoEncontradoError
from censoescolarapi.services.indicadores_tarefa_service import processar_tarefa_indicadores
from censoescolarapi.services.instituicao_ensino_service import (
    InstituicaoEnsinoService,
    get_instituicao_ensino_service,
)
from censoescolarapi.services.tarefas import tarefas_indicadores


router = APIRouter(prefix="/instituicoesensino", tags=["indicadores"])


@router.get("/indicadores", response_model=Indicadores,
            responses={404: {"description": "UF ou ano do censo não encontrado"}})
def get(params: Annotated[IndicadoresQuery, Query()],
        service: Annotated[InstituicaoEnsinoService, Depends(get_instituicao_ensino_service)]):
    return service.get_indicadores(params.co_uf, params.nu_ano_censo)


def _tarefa_saida(request: Request, tarefa: dict) -> dict:
    task_id = tarefa["task_id"]
    return {
        **{k: v for k, v in tarefa.items() if k != "resultado"},
        "links": {
            "status": request.app.url_path_for("status_tarefa_indicadores", task_id=task_id),
            "resultado": request.app.url_path_for("resultado_tarefa_indicadores", task_id=task_id),
        },
    }


def _obter_tarefa(task_id: str) -> dict:
    tarefa = tarefas_indicadores.obter(task_id)
    if tarefa is None:
        raise NaoEncontradoError("Tarefa não encontrada")
    return tarefa


@router.get("/indicadores/polling", response_model=TarefaIndicadores, status_code=status.HTTP_202_ACCEPTED,
            responses={202: {"description": "Tarefa criada; acompanhe pelo link de status (cabeçalho Location)"}})
def criar_tarefa_indicadores(params: Annotated[IndicadoresQuery, Query()], background_tasks: BackgroundTasks,
                             request: Request, response: Response):
    
    tarefa = tarefas_indicadores.criar({"co_uf": params.co_uf, "nu_ano_censo": params.nu_ano_censo})
    
    background_tasks.add_task(processar_tarefa_indicadores, tarefa["task_id"])

    saida = _tarefa_saida(request, tarefa)
    
    response.headers["Location"] = saida["links"]["status"]
    
    return saida


@router.get("/indicadores/{task_id}/status", name="status_tarefa_indicadores", response_model=TarefaIndicadores,
            responses={404: {"description": "Tarefa não encontrada"}})
def status_tarefa_indicadores(task_id: str, request: Request):
    return _tarefa_saida(request, _obter_tarefa(task_id))


@router.get("/indicadores/{task_id}/resultado", name="resultado_tarefa_indicadores", response_model=Indicadores,
            responses={
                404: {"description": "Tarefa não encontrada, ou UF/ano do censo não encontrado"},
                409: {"description": "Resultado ainda não disponível (tarefa pendente ou processando)"},
                500: {"description": "Falha ao calcular os indicadores"},
            })
def resultado_tarefa_indicadores(task_id: str):
    tarefa = _obter_tarefa(task_id)

    if tarefa["status"] == StatusTarefa.CONCLUIDA:
        return tarefa["resultado"]

    if tarefa["status"] == StatusTarefa.ERRO:
        erro = tarefa["erro"]
        return JSONResponse(status_code=erro["status_code"], content={"mensagem": erro["mensagem"]})

    return JSONResponse(status_code=status.HTTP_409_CONFLICT,
                        content={"mensagem": "Resultado ainda não disponível", "status": tarefa["status"].value})
