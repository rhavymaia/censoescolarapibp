"""Recria as tabelas e carrega os dados.

Uso:
    uv run init-db [microdados ...]

Cada argumento é o .zip dos microdados do Censo Escolar (INEP) de um ano, ou a pasta com os CSVs.
Também podem vir da variável CENSO_DADOS no .env, separados por ":".
Sem nenhum, carrega o seed instituicoes.json.

Formatos suportados (detectados pelos arquivos presentes):
    - "ed_basica" (2021 a 2024): microdados_ed_basica_AAAA.csv, com matrícula e infraestrutura
      no mesmo arquivo, e suplemento_cursos_tecnicos_AAAA.csv (só a partir de 2023).
    - "tabelas" (2025): Tabela_Matricula, Tabela_Escola e Tabela_Curso_Tecnico.

ATENÇÃO: apaga e recria tb_instituicao_ensino, tb_curso_tecnico, tb_instituicao_curso,
tb_uf e tb_municipio.
"""
import csv
import io
import os
import re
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

TAMANHO_LOTE = 5000

# Arquivos de cada formato (nome do arquivo, sem a pasta; sem diferenciar maiúsculas)
PADRAO_ED_BASICA = re.compile(r"microdados_ed_basica_(\d{4})\.csv$", re.IGNORECASE)
PADRAO_SUPLEMENTO_CURSOS = re.compile(r"suplemento_cursos_tecnicos_(\d{4})\.csv$", re.IGNORECASE)
PADRAO_TABELA_MATRICULA = re.compile(r"Tabela_Matricula_(\d{4})(_V\d+)?\.csv$", re.IGNORECASE)
PADRAO_TABELA_ESCOLA = re.compile(r"Tabela_Escola_(\d{4})(_V\d+)?\.csv$", re.IGNORECASE)
PADRAO_TABELA_CURSO = re.compile(r"Tabela_Curso_Tecnico_(\d{4})(_V\d+)?\.csv$", re.IGNORECASE)

# Colunas de matrícula -> tb_instituicao_ensino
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

# Colunas de infraestrutura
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


# ---------------------------------------------------------------------------
# Leitura dos microdados (zip ou pasta)
# ---------------------------------------------------------------------------
class Microdados:
    def __init__(self, caminho):
        self.caminho = Path(caminho)
        if self.caminho.is_file():
            self.zip = zipfile.ZipFile(self.caminho)
            self.arquivos = [n for n in self.zip.namelist() if n.lower().endswith(".csv")]
        else:
            self.zip = None
            self.arquivos = [str(p) for p in self.caminho.rglob("*") if p.suffix.lower() == ".csv"]

        self.ed_basica = self._procurar(PADRAO_ED_BASICA)
        self.suplemento_cursos = self._procurar(PADRAO_SUPLEMENTO_CURSOS)
        self.tabela_matricula = self._procurar(PADRAO_TABELA_MATRICULA)
        self.tabela_escola = self._procurar(PADRAO_TABELA_ESCOLA)
        self.tabela_curso = self._procurar(PADRAO_TABELA_CURSO)

        if self.ed_basica:
            self.formato = "ed_basica"
            self.ano = int(PADRAO_ED_BASICA.search(self.ed_basica).group(1))
        elif self.tabela_matricula and self.tabela_escola:
            self.formato = "tabelas"
            self.ano = int(PADRAO_TABELA_MATRICULA.search(self.tabela_matricula).group(1))
        else:
            raise ValueError(f"{self.caminho}: formato de microdados não reconhecido")

    def __str__(self):
        return f"{self.caminho.name} ({self.ano}, formato {self.formato})"

    def _procurar(self, padrao):
        return next((a for a in self.arquivos if padrao.search(a.rsplit("/", 1)[-1])), None)

    @contextmanager
    def abrir(self, arquivo):
        if self.zip:
            with self.zip.open(arquivo) as binario:
                yield io.TextIOWrapper(binario, encoding="latin1", newline="")
        else:
            with open(arquivo, encoding="latin1", newline="") as texto:
                yield texto

    def linhas(self, arquivo):
        logger.info(f"Lendo {arquivo.rsplit('/', 1)[-1]}")
        with self.abrir(arquivo) as texto:
            yield from csv.DictReader(texto, delimiter=";")

    # Fontes comuns aos dois formatos -------------------------------------
    def linhas_escola(self):
        """Linhas com matrícula + infraestrutura de cada escola."""
        if self.formato == "ed_basica":
            # Um arquivo só, com tudo.
            yield from self.linhas(self.ed_basica)
            return

        # 2025: infraestrutura em Tabela_Escola, matrícula em Tabela_Matricula.
        infraestrutura = {
            linha["CO_ENTIDADE"]: {c: linha[c] for c in COLUNAS_INFRAESTRUTURA}
            for linha in self.linhas(self.tabela_escola)
        }
        vazio = dict.fromkeys(COLUNAS_INFRAESTRUTURA, "")
        for linha in self.linhas(self.tabela_matricula):
            yield {**linha, **infraestrutura.get(linha["CO_ENTIDADE"], vazio)}

    def linhas_cursos(self):
        arquivo = self.suplemento_cursos or self.tabela_curso
        if arquivo is None:
            logger.warning(f"{self.ano}: microdados sem arquivo de cursos técnicos")
            return
        yield from self.linhas(arquivo)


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


def carregar_instituicoes(cursor, microdados):
    registros = []
    vistos = set()
    sem_matricula = 0
    for linha in microdados.linhas_escola():
        # Mesmo critério nos dois formatos: só escolas com matrícula na educação básica
        # (a Tabela_Matricula de 2025 já vem assim; o ed_basica traz também paralisadas e extintas).
        if para_int(linha["QT_MAT_BAS"], 0) <= 0:
            sem_matricula += 1
            continue

        co_entidade = linha["CO_ENTIDADE"]
        if co_entidade in vistos:
            logger.warning(f"{microdados.ano}: CO_ENTIDADE {co_entidade} repetido - ignorado")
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
        for origem, destino in COLUNAS_INFRAESTRUTURA.items():
            registro[destino] = para_bool(linha[origem])
        registros.append(registro)

    total = inserir_em_lotes(cursor, "tb_instituicao_ensino", COLUNAS_INSTITUICAO, registros)
    logger.info(f"{microdados.ano}: {total} instituições inseridas ({sem_matricula} sem matrícula ignoradas)")


def ler_cursos(microdados, catalogo, vinculos):
    """Acumula o catálogo de cursos e os vínculos (co_entidade, ano, co_curso) -> [qt_cursos, qt_matriculas]."""
    for linha in microdados.linhas_cursos():
        co_curso = para_int(linha["CO_CURSO_EDUC_PROFISSIONAL"])
        if co_curso is None:
            continue
        # Os anos são lidos em ordem crescente: fica o nome do ano mais recente.
        catalogo[co_curso] = {
            "co_curso": co_curso,
            "nome": linha["NO_CURSO_EDUC_PROFISSIONAL"],
            "codigo_area": para_int(linha["ID_AREA_CURSO_PROFISSIONAL"]),
            "nome_area": linha["NO_AREA_CURSO_PROFISSIONAL"] or None,
        }

        chave = (linha["CO_ENTIDADE"], microdados.ano, co_curso)
        qt_curso = para_int(linha["QT_CURSO_TEC"], 0)
        qt_mat = para_int(linha["QT_MAT_CURSO_TEC"], 0)
        if chave in vinculos:
            vinculos[chave][0] += qt_curso
            vinculos[chave][1] += qt_mat
        else:
            vinculos[chave] = [qt_curso, qt_mat]


def carregar_cursos(cursor, catalogo, vinculos):
    inserir_em_lotes(cursor, "tb_curso_tecnico", COLUNAS_CURSO, list(catalogo.values()))
    logger.info(f"{len(catalogo)} cursos técnicos inseridos")

    cursor.execute("SELECT co_curso, id FROM tb_curso_tecnico")
    ids_curso = dict(cursor.fetchall())
    cursor.execute("SELECT co_entidade, nu_ano_censo, id FROM tb_instituicao_ensino")
    ids_instituicao = {(co_entidade, ano): id for co_entidade, ano, id in cursor.fetchall()}

    registros = []
    sem_instituicao = 0
    for (co_entidade, ano, co_curso), (qt_curso, qt_mat) in vinculos.items():
        instituicao_id = ids_instituicao.get((co_entidade, ano))
        if instituicao_id is None:
            sem_instituicao += 1
            continue
        registros.append({
            "instituicao_ensino_id": instituicao_id,
            "curso_id": ids_curso[co_curso],
            "ano_censo": ano,
            "quantidade_cursos": qt_curso,
            "quantidade_matriculas": qt_mat,
        })

    total = inserir_em_lotes(cursor, "tb_instituicao_curso", COLUNAS_VINCULO, registros)
    logger.info(f"{total} vínculos instituição x curso inseridos ({sem_instituicao} sem instituição carregada)")


def carregar_microdados(cursor, caminhos):
    fontes = sorted((Microdados(c) for c in caminhos), key=lambda m: m.ano)
    anos = [m.ano for m in fontes]
    if len(anos) != len(set(anos)):
        raise ValueError(f"Mais de um arquivo para o mesmo ano: {anos}")

    catalogo, vinculos = {}, {}
    for microdados in fontes:
        logger.info(f"Carregando {microdados}")
        carregar_instituicoes(cursor, microdados)
        ler_cursos(microdados, catalogo, vinculos)

    carregar_cursos(cursor, catalogo, vinculos)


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
    caminhos = sys.argv[1:] or [c for c in os.environ.get("CENSO_DADOS", "").split(os.pathsep) if c]

    inexistentes = [c for c in caminhos if not Path(c).exists()]
    if inexistentes:
        sys.exit(f"Caminho(s) não encontrado(s): {', '.join(inexistentes)}")

    connection = get_connection()
    try:
        recriar_tabelas(connection)
        with connection.cursor() as cursor:
            if caminhos:
                carregar_microdados(cursor, caminhos)
            else:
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
