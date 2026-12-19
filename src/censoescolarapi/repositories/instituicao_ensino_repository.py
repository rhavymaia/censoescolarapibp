from psycopg2 import Error as DatabaseError
from psycopg2.errors import UniqueViolation

from censoescolarapi.helpers.database import Database
from censoescolarapi.models.instituicao_ensino import InstituicaoEnsino
from censoescolarapi.services.excecoes import ConflitoError

MENSAGEM_DUPLICADA = "Instituição já cadastrada para o ano informado"

# Campos obrigatórios: sempre gravados no INSERT e no UPDATE.
CAMPOS_OBRIGATORIOS = (
    "no_entidade", "co_entidade", "no_uf", "sg_uf", "co_uf", "no_municipio",
    "co_municipio", "nu_ano_censo", "qt_mat_bas", "qt_mat_inf", "qt_mat_fund",
    "qt_mat_med", "qt_mat_prof", "qt_mat_eja", "qt_mat_esp",
)

# Indicadores de infraestrutura: opcionais. No UPDATE, só os enviados são alterados.
CAMPOS_INFRAESTRUTURA = (
    "in_internet", "in_biblioteca", "in_laboratorio_informatica",
    "in_quadra_esportes", "in_acessibilidade_inexistente", "in_agua_potavel",
    "in_esgoto_inexistente",
)

COLUNAS_SELECT = ", ".join(("id", *CAMPOS_OBRIGATORIOS, *CAMPOS_INFRAESTRUTURA, "created_at AS created"))


class InstituicaoEnsinoRepository():

    def __init__(self, db: Database):
        self.db = db

    def row_to_instituicao(self, cursor, row):
        colunas = [coluna.name for coluna in cursor.description]
        return InstituicaoEnsino(**dict(zip(colunas, row)))

    def getInstituicoes(self, limit, offset, nu_ano_censo=None):
        connection = self.db.connection
        try:
            filtro_ano = "AND nu_ano_censo = %(ano)s" if nu_ano_censo is not None else ""
            cursor = connection.cursor()
            cursor.execute(f"""
                SELECT {COLUNAS_SELECT}
                FROM tb_instituicao_ensino
                WHERE deleted_at IS NULL {filtro_ano}
                ORDER BY id
                LIMIT %(limit)s OFFSET %(offset)s
            """, {"ano": nu_ano_censo, "limit": limit, "offset": offset})
            rows = cursor.fetchall()

            return [self.row_to_instituicao(cursor, row) for row in rows]
        except DatabaseError:
            connection.rollback()
            raise

    def countInstituicoes(self, nu_ano_censo=None):
        connection = self.db.connection
        try:
            filtro_ano = "AND nu_ano_censo = %(ano)s" if nu_ano_censo is not None else ""
            cursor = connection.cursor()
            cursor.execute(f"""
                SELECT COUNT(id)
                FROM tb_instituicao_ensino
                WHERE deleted_at IS NULL {filtro_ano}
            """, {"ano": nu_ano_censo})
            return cursor.fetchone()[0]
        except DatabaseError:
            connection.rollback()
            raise

    def getInstituicao(self, id):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute(f"""
                SELECT {COLUNAS_SELECT}
                FROM tb_instituicao_ensino
                WHERE id = %s AND deleted_at IS NULL
            """, (id,))
            row = cursor.fetchone()

            if row is None:
                return None

            return self.row_to_instituicao(cursor, row)
        except DatabaseError:
            connection.rollback()
            raise

    def getAnoMaisRecente(self):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT MAX(nu_ano_censo) FROM tb_instituicao_ensino WHERE deleted_at IS NULL")
            return cursor.fetchone()[0]
        except DatabaseError:
            connection.rollback()
            raise

    def existeAno(self, nu_ano_censo):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT 1 FROM tb_instituicao_ensino
                WHERE nu_ano_censo = %s AND deleted_at IS NULL
                LIMIT 1
            """, (nu_ano_censo,))
            return cursor.fetchone() is not None
        except DatabaseError:
            connection.rollback()
            raise

    def getIndicadores(self, nu_ano_censo, co_uf=None):
        connection = self.db.connection
        try:
            filtro_uf = "AND co_uf = %(co_uf)s" if co_uf is not None else ""
            cursor = connection.cursor()
            cursor.execute(f"""
                SELECT
                    COUNT(*) AS qt_instituicao_ensino,
                    COUNT(*) FILTER (WHERE in_internet IS TRUE) AS qt_internet,
                    COUNT(*) FILTER (WHERE in_biblioteca IS TRUE) AS qt_biblioteca,
                    COUNT(*) FILTER (WHERE in_laboratorio_informatica IS TRUE) AS qt_lab_informatica,
                    COUNT(*) FILTER (WHERE in_quadra_esportes IS TRUE) AS qt_quadra_esportes,
                    COUNT(*) FILTER (WHERE in_acessibilidade_inexistente IS FALSE) AS qt_acessibilidade,
                    COUNT(*) FILTER (WHERE in_agua_potavel IS TRUE) AS qt_agua_potavel,
                    COUNT(*) FILTER (WHERE in_esgoto_inexistente IS FALSE) AS qt_esgoto
                FROM tb_instituicao_ensino
                WHERE deleted_at IS NULL AND nu_ano_censo = %(ano)s {filtro_uf}
            """, {"co_uf": co_uf, "ano": nu_ano_censo})
            colunas = [coluna.name for coluna in cursor.description]
            return dict(zip(colunas, cursor.fetchone()))
        except DatabaseError:
            connection.rollback()
            raise

    def inserirInstituicao(self, data):
        connection = self.db.connection
        try:
            campos = (*CAMPOS_OBRIGATORIOS, *CAMPOS_INFRAESTRUTURA)
            cursor = connection.cursor()
            cursor.execute(f"""
                INSERT INTO tb_instituicao_ensino ({", ".join(campos)})
                VALUES ({", ".join(["%s"] * len(campos))})
                RETURNING id
            """, tuple(data.get(campo) for campo in campos))
            id = cursor.fetchone()[0]

            connection.commit()

            return self.getInstituicao(id)
        except UniqueViolation:
            connection.rollback()
            raise ConflitoError(MENSAGEM_DUPLICADA)
        except DatabaseError:
            connection.rollback()
            raise

    def atualizarInstituicao(self, id, data):
        connection = self.db.connection
        try:
            # Os nomes de coluna vêm das tuplas acima (nunca do usuário); os valores vão como parâmetros.
            campos = [*CAMPOS_OBRIGATORIOS, *(c for c in CAMPOS_INFRAESTRUTURA if c in data)]
            cursor = connection.cursor()
            cursor.execute(f"""
                UPDATE tb_instituicao_ensino
                SET {", ".join(f"{campo} = %s" for campo in campos)}
                WHERE id = %s AND deleted_at IS NULL
            """, (*(data[campo] for campo in campos), id))
            atualizada = cursor.rowcount > 0

            if not atualizada:
                connection.rollback()
                return None

            connection.commit()

            return self.getInstituicao(id)
        except UniqueViolation:
            connection.rollback()
            raise ConflitoError(MENSAGEM_DUPLICADA)
        except DatabaseError:
            connection.rollback()
            raise

    def softDeleteInstituicao(self, id):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute("""
                UPDATE tb_instituicao_ensino
                SET deleted_at = CURRENT_TIMESTAMP
                WHERE id = %s AND deleted_at IS NULL
            """, (id,))
            removida = cursor.rowcount > 0

            connection.commit()

            return removida
        except DatabaseError:
            connection.rollback()
            raise
