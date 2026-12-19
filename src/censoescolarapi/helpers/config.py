from censoescolarapi.helpers.environment import environment

# Atraso artificial (segundos) no cálculo assíncrono dos indicadores, só para demonstrar o polling:
# a consulta real leva menos de 1 s e terminaria antes da primeira consulta de status.
INDICADORES_ATRASO_SEGUNDOS = float(environment.get("INDICADORES_ATRASO_SEGUNDOS") or 0)

# Origens (separadas por vírgula) autorizadas a chamar a API pelo navegador (CORS), por exemplo um app React.
CORS_ORIGINS = [
    origem.strip()
    for origem in (environment.get("CORS_ORIGINS") or "http://localhost:5173,http://localhost:3000").split(",")
    if origem.strip()
]
