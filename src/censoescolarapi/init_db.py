"""Recria as tabelas e carrega os dados.

Uso:
    uv run init-db [caminho dos microdados]

O caminho pode ser o .zip dos microdados do Censo Escolar (INEP) ou a pasta com os CSVs.
Também pode vir da variável CENSO_DADOS no .env. Sem caminho, carrega o seed instituicoes.json.

ATENÇÃO: apaga e recria tb_instituicao_ensino, tb_curso_tecnico, tb_instituicao_curso,
tb_uf e tb_municipio.
"""
import csv
import io
import os
import sys
import zipfile
from contextlib import contextmanager
from pathlib import Path

from psycopg2.extras import execute_values

from censoescolarapi.helpers.database import get_connection
from censoescolarapi.helpers.file import read
from censoescolarapi.helpers.logger import logger

# Raiz do projeto: src/censoescolarapi/init_db.py -> ../../
RAIZ = Path(__file__).resolve().parents[2]

ANO_CENSO = 2025
TAMANHO_LOTE = 5000

ARQUIVO_ESCOLA = "Tabela_Escola_2025_V2.csv"
ARQUIVO_MATRICULA = "Tabela_Matricula_2025_V2.csv"
ARQUIVO_CURSO_TECNICO = "Tabela_Curso_Tecnico_2025_V2.csv"

# Tabela_Matricula -> tb_instituicao_ensino
COLUNAS_MATRICULA = {
    "NO_ENTIDADE": "no_entidade",
    "CO_ENTIDADE": "co_entidade",
    "NO_UF": "no_uf",
    "SG_UF": "sg_uf",
    "CO_UF": "co_uf",
    "NO_MUNICIPIO": "no_municipio",
    "CO_MUNICIPIO": "co_municipio",
    "NU_ANO_CENSO": "nu_ano_censo",
    "QT_MAT_BAS": "qt_mat_bas",
    "QT_MAT_INF": "qt_mat_inf",
    "QT_MAT_FUND": "qt_mat_fund",
    "QT_MAT_MED": "qt_mat_med",
    "QT_MAT_PROF": "qt_mat_prof",
    "QT_MAT_EJA": "qt_mat_eja",
    "QT_MAT_ESP": "qt_mat_esp",
}
COLUNAS_INTEIRAS = {"co_uf", "co_municipio", "nu_ano_censo"}

# Tabela_Escola -> indicadores de infraestrutura
COLUNAS_INFRAESTRUTURA = {
    "IN_INTERNET": "in_internet",
    "IN_BIBLIOTECA": "in_biblioteca",
    "IN_LABORATORIO_INFORMATICA": "in_laboratorio_informatica",
    "IN_QUADRA_ESPORTES": "in_quadra_esportes",
    "IN_ACESSIBILIDADE_INEXISTENTE": "in_acessibilidade_inexistente",
    "IN_AGUA_POTAVEL": "in_agua_potavel",
    "IN_ESGOTO_INEXISTENTE": "in_esgoto_inexistente",
}

COLUNAS_INSTITUICAO = [*COLUNAS_MATRICULA.values(), *COLUNAS_INFRAESTRUTURA.values()]
COLUNAS_CURSO = ["co_curso", "nome", "codigo_area", "nome_area"]
COLUNAS_VINCULO = ["instituicao_ensino_id", "curso_id", "ano_censo", "quantidade_cursos", "quantidade_matriculas"]


def para_int(valor, padrao=None):
    valor = (valor or "").strip()
    return int(float(valor)) if valor else padrao


def para_bool(valor):
    valor = (valor or "").strip()
    if valor == "":
        return None
    return valor == "1"


class Microdados:
    def __init__(self, caminho):
        self.caminho = Path(caminho)
        self.zip = zipfile.ZipFile(self.caminho) if self.caminho.is_file() else None

    @contextmanager
    def abrir(self, nome_arquivo):
        if self.zip:
            membro = next((n for n in self.zip.namelist() if n.endswith("/" + nome_arquivo)), None)
            if membro is None:
                raise FileNotFoundError(f"{nome_arquivo} não encontrado em {self.caminho}")
            with self.zip.open(membro) as binario:
                yield io.TextIOWrapper(binario, encoding="latin1", newline="")
        else:
            with open(self.caminho / nome_arquivo, encoding="latin1", newline="") as arquivo:
                yield arquivo

    def linhas(self, nome_arquivo):
        with self.abrir(nome_arquivo) as arquivo:
            yield from csv.DictReader(arquivo, delimiter=";")


# ---------------------------------------------------------------------------
# DDL
# ---------------------------------------------------------------------------
def executar_script(connection, caminho):
    with connection.cursor() as cursor, open(caminho, encoding="utf-8") as arquivo:
        cursor.execute(arquivo.read())
    connection.commit()


def recriar_tabelas(connection):
    logger.info("Removendo tabelas existentes")
    with connection.cursor() as cursor:
        cursor.execute("""
            DROP TABLE IF EXISTS tb_instituicao_curso;
            DROP TABLE IF EXISTS tb_curso_tecnico;
            DROP TABLE IF EXISTS tb_instituicao_ensino;
        """)
    connection.commit()

    logger.info("Criando tb_uf e tb_municipio (dataset/uf_municipio_ibge.sql)")
    executar_script(connection, RAIZ / "dataset" / "uf_municipio_ibge.sql")

    logger.info("Criando tabelas (schema.sql)")
    executar_script(connection, RAIZ / "schema.sql")


# ---------------------------------------------------------------------------
# DML
# ---------------------------------------------------------------------------
def inserir_em_lotes(cursor, tabela, colunas, registros):
    execute_values(
        cursor,
        f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES %s",
        [tuple(registro[c] for c in colunas) for registro in registros],
        page_size=TAMANHO_LOTE,
    )
    return len(registros)


def mapa(cursor, sql):
    cursor.execute(sql)
    return dict(cursor.fetchall())


# ---------------------------------------------------------------------------
# Carga dos microdados
# ---------------------------------------------------------------------------
def ler_infraestrutura(microdados):
    logger.info(f"Lendo {ARQUIVO_ESCOLA}")
    infraestrutura = {}
    for linha in microdados.linhas(ARQUIVO_ESCOLA):
        infraestrutura[linha["CO_ENTIDADE"]] = {
            destino: para_bool(linha[origem])
            for origem, destino in COLUNAS_INFRAESTRUTURA.items()
        }
    logger.info(f"{len(infraestrutura)} escolas com dados de infraestrutura")
    return infraestrutura


def carregar_instituicoes(cursor, microdados):
    infraestrutura = ler_infraestrutura(microdados)
    vazio = dict.fromkeys(COLUNAS_INFRAESTRUTURA.values())

    logger.info(f"Lendo {ARQUIVO_MATRICULA}")
    registros = []
    vistos = set()
    for linha in microdados.linhas(ARQUIVO_MATRICULA):
        co_entidade = linha["CO_ENTIDADE"]
        if co_entidade in vistos:
            logger.warning(f"CO_ENTIDADE {co_entidade} repetido - ignorado")
            continue
        vistos.add(co_entidade)

        registro = {}
        for origem, destino in COLUNAS_MATRICULA.items():
            valor = linha[origem]
            if destino.startswith("qt_"):
                valor = para_int(valor, 0)
            elif destino in COLUNAS_INTEIRAS:
                valor = para_int(valor)
            registro[destino] = valor
        registro.update(infraestrutura.get(co_entidade, vazio))
        registros.append(registro)

    total = inserir_em_lotes(cursor, "tb_instituicao_ensino", COLUNAS_INSTITUICAO, registros)
    logger.info(f"{total} instituições inseridas")


def carregar_cursos(cursor, microdados):
    ids_instituicao = mapa(cursor, "SELECT co_entidade, id FROM tb_instituicao_ensino")

    logger.info(f"Lendo {ARQUIVO_CURSO_TECNICO}")
    catalogo = {}
    vinculos = {}
    for linha in microdados.linhas(ARQUIVO_CURSO_TECNICO):
        co_curso = para_int(linha["CO_CURSO_EDUC_PROFISSIONAL"])
        if co_curso is None:
            continue
        catalogo.setdefault(co_curso, {
            "co_curso": co_curso,
            "nome": linha["NO_CURSO_EDUC_PROFISSIONAL"],
            "codigo_area": para_int(linha["ID_AREA_CURSO_PROFISSIONAL"]),
            "nome_area": linha["NO_AREA_CURSO_PROFISSIONAL"] or None,
        })

        instituicao_id = ids_instituicao.get(linha["CO_ENTIDADE"])
        if instituicao_id is None:
            continue
        chave = (instituicao_id, co_curso)
        qt_curso = para_int(linha["QT_CURSO_TEC"], 0)
        qt_mat = para_int(linha["QT_MAT_CURSO_TEC"], 0)
        if chave in vinculos:
            vinculos[chave][0] += qt_curso
            vinculos[chave][1] += qt_mat
        else:
            vinculos[chave] = [qt_curso, qt_mat]

    inserir_em_lotes(cursor, "tb_curso_tecnico", COLUNAS_CURSO, list(catalogo.values()))
    logger.info(f"{len(catalogo)} cursos técnicos inseridos")

    ids_curso = mapa(cursor, "SELECT co_curso, id FROM tb_curso_tecnico")
    registros = [
        {
            "instituicao_ensino_id": instituicao_id,
            "curso_id": ids_curso[co_curso],
            "ano_censo": ANO_CENSO,
            "quantidade_cursos": qt_curso,
            "quantidade_matriculas": qt_mat,
        }
        for (instituicao_id, co_curso), (qt_curso, qt_mat) in vinculos.items()
    ]
    total = inserir_em_lotes(cursor, "tb_instituicao_curso", COLUNAS_VINCULO, registros)
    logger.info(f"{total} vínculos instituição x curso inseridos")


# ---------------------------------------------------------------------------
# Seed de desenvolvimento (sem microdados)
# ---------------------------------------------------------------------------
def carregar_seed_json(cursor):
    logger.warning("Microdados não informados - usando instituicoes.json")
    instituicoes = read(RAIZ / "instituicoes.json") or []
    registros = [
        {c: (str(i[c]) if c == "co_entidade" else i.get(c)) for c in COLUNAS_INSTITUICAO}
        for i in instituicoes
    ]
    total = inserir_em_lotes(cursor, "tb_instituicao_ensino", COLUNAS_INSTITUICAO, registros)
    logger.info(f"{total} instituições inseridas (seed)")


def main():
    caminho = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CENSO_DADOS")

    connection = get_connection()
    try:
        recriar_tabelas(connection)
        with connection.cursor() as cursor:
            if caminho and Path(caminho).exists():
                microdados = Microdados(caminho)
                carregar_instituicoes(cursor, microdados)
                carregar_cursos(cursor, microdados)
            else:
                if caminho:
                    logger.warning(f"Caminho {caminho} não encontrado")
                carregar_seed_json(cursor)
        connection.commit()
        logger.info("Carga concluída")
    except Exception:
        connection.rollback()
        logger.exception("Falha na carga - alterações desfeitas")
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
