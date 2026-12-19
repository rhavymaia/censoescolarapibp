from psycopg2 import Error as DatabaseError

from censoescolarapi.helpers.database import Database


class InstituicaoCursoRepository():

    def __init__(self, db: Database):
        self.db = db

    def getCursosByInstituicao(self, instituicao_id):
        connection = self.db.connection
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT ic.id,
                       c.co_curso,
                       c.nome        AS no_curso,
                       c.codigo_area AS co_area,
                       c.nome_area   AS no_area,
                       ic.ano_censo,
                       ic.quantidade_cursos,
                       ic.quantidade_matriculas
                FROM tb_instituicao_curso ic
                JOIN tb_curso_tecnico c ON c.id = ic.curso_id
                WHERE ic.instituicao_ensino_id = %s
                ORDER BY c.nome
            """, (instituicao_id,))
            colunas = [coluna.name for coluna in cursor.description]
            return [dict(zip(colunas, row)) for row in cursor.fetchall()]
        except DatabaseError:
            connection.rollback()
            raise
