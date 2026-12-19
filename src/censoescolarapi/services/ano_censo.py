from censoescolarapi.repositories.instituicao_ensino_repository import InstituicaoEnsinoRepository
from censoescolarapi.services.excecoes import NaoEncontradoError


def resolver_ano(instituicaoEnsinoRepository: InstituicaoEnsinoRepository, nu_ano_censo=None):
    """Ano informado (se houver dados dele) ou, sem ano, o mais recente carregado."""
    if nu_ano_censo is None:
        ano = instituicaoEnsinoRepository.getAnoMaisRecente()
        if ano is None:
            raise NaoEncontradoError("Nenhum ano do censo carregado")
        return ano

    if not instituicaoEnsinoRepository.existeAno(nu_ano_censo):
        raise NaoEncontradoError(f"Ano do censo {nu_ano_censo} não encontrado")
    return nu_ano_censo
