from psycopg2 import Error as DatabaseError

from censoescolarapi.helpers.database import Database


class LocalidadeRepository():

    def __init__(self, db: Database):
        self.db = db

    def existeUf(self, co_uf):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT 1 FROM tb_uf WHERE co_uf = %s", (co_uf,))
            return cursor.fetchone() is not None
        except DatabaseError:
            connection.rollback()
            raise

    def countMunicipios(self, co_uf=None):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            if co_uf is None:
                cursor.execute("SELECT COUNT(id) FROM tb_municipio")
            else:
                cursor.execute("SELECT COUNT(id) FROM tb_municipio WHERE co_uf = %s", (co_uf,))
            return cursor.fetchone()[0]
        except DatabaseError:
            connection.rollback()
            raise

    def getResumoMunicipios(self, nu_ano_censo, limit, offset):
        """Todos os municípios (inclusive os sem instituição, com zero), com o total de instituições e matrículas do ano."""
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT m.co_municipio,
                       m.no_municipio,
                       m.co_uf,
                       u.no_uf,
                       COALESCE(r.qt_instituicao_ensino, 0) AS qt_instituicao_ensino,
                       COALESCE(r.qt_matricula, 0)          AS qt_matricula
                FROM tb_municipio m
                JOIN tb_uf u ON u.co_uf = m.co_uf
                LEFT JOIN (
                    SELECT co_municipio,
                           COUNT(id)       AS qt_instituicao_ensino,
                           SUM(qt_mat_bas) AS qt_matricula
                    FROM tb_instituicao_ensino
                    WHERE deleted_at IS NULL AND nu_ano_censo = %s
                    GROUP BY co_municipio
                ) r ON r.co_municipio = m.co_municipio
                ORDER BY m.co_municipio
                LIMIT %s OFFSET %s
            """, (nu_ano_censo, limit, offset))
            colunas = [coluna.name for coluna in cursor.description]
            return [dict(zip(colunas, row)) for row in cursor.fetchall()]
        except DatabaseError:
            connection.rollback()
            raise

    def _listar(self, sql, params=()):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute(sql, params)
            colunas = [coluna.name for coluna in cursor.description]
            return [dict(zip(colunas, row)) for row in cursor.fetchall()]
        except DatabaseError:
            connection.rollback()
            raise

    def getUfs(self):
        return self._listar('SELECT co_uf, no_uf FROM tb_uf ORDER BY no_uf COLLATE "pt-BR-x-icu"')

    def getMunicipiosPorUf(self, co_uf):
        return self._listar("""
            SELECT co_municipio, no_municipio, co_uf
            FROM tb_municipio
            WHERE co_uf = %s
            ORDER BY no_municipio COLLATE "pt-BR-x-icu"
        """, (co_uf,))

    def getMunicipios(self, limit, offset, co_uf=None):
        filtro_uf = "WHERE co_uf = %(co_uf)s" if co_uf is not None else ""
        return self._listar(f"""
            SELECT co_municipio, no_municipio, co_uf
            FROM tb_municipio
            {filtro_uf}
            ORDER BY co_municipio
            LIMIT %(limit)s OFFSET %(offset)s
        """, {"co_uf": co_uf, "limit": limit, "offset": offset})
