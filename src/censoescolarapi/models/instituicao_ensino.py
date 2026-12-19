from datetime import datetime


class InstituicaoEnsino:

    def __init__(
        self,
        no_entidade,
        co_entidade,
        no_uf,
        sg_uf,
        co_uf,
        no_municipio,
        co_municipio,
        nu_ano_censo,
        qt_mat_bas,
        qt_mat_inf,
        qt_mat_fund,
        qt_mat_med,
        qt_mat_prof,
        qt_mat_eja,
        qt_mat_esp,
        in_internet=None,
        in_biblioteca=None,
        in_laboratorio_informatica=None,
        in_quadra_esportes=None,
        in_acessibilidade_inexistente=None,
        in_agua_potavel=None,
        in_esgoto_inexistente=None,
        id=None,
        created=None
    ):
        self.id = id
        self.no_entidade = no_entidade
        self.co_entidade = co_entidade
        self.no_uf = no_uf
        self.sg_uf = sg_uf
        self.co_uf = co_uf
        self.no_municipio = no_municipio
        self.co_municipio = co_municipio
        self.nu_ano_censo = nu_ano_censo
        self.qt_mat_bas = qt_mat_bas
        self.qt_mat_inf = qt_mat_inf
        self.qt_mat_fund = qt_mat_fund
        self.qt_mat_med = qt_mat_med
        self.qt_mat_prof = qt_mat_prof
        self.qt_mat_eja = qt_mat_eja
        self.qt_mat_esp = qt_mat_esp
        self.in_internet = in_internet
        self.in_biblioteca = in_biblioteca
        self.in_laboratorio_informatica = in_laboratorio_informatica
        self.in_quadra_esportes = in_quadra_esportes
        self.in_acessibilidade_inexistente = in_acessibilidade_inexistente
        self.in_agua_potavel = in_agua_potavel
        self.in_esgoto_inexistente = in_esgoto_inexistente
        if isinstance(created, str):
            created = datetime.fromisoformat(created)
        self.created = created
