# ==========================================
# FM27 Scouting Tool
# Made by Rodrigo Pinto (© 2026)
# ==========================================


from models import Jogador
from datetime import date


def filtrar_jogadores(
    jogadores: list[Jogador],
    posicao_desejada: str | None = None,
    posicoes_desejadas: list[str] | tuple[str, ...] | None = None,
    modo_posicao: str = "ou",  # "ou" | "e"
    familiaridade_posicao_min: int = 15,
    idade_max: int | None = None,
    idade_min: int = 0,
    salario_max: int | None = None,
    valor_max: int | None = None,
    nome_pesquisa: str | None = None,
    atributos_minimos: dict[str, float] | None = None,
) -> list[Jogador]:
    filtrados = []
    termo_nome = nome_pesquisa.strip().lower() if nome_pesquisa else None

    lista_posicoes: list[str] = []
    if posicoes_desejadas:
        lista_posicoes = [p.strip().lower() for p in posicoes_desejadas if p and p.strip()]
    elif posicao_desejada:
        lista_posicoes = [posicao_desejada.strip().lower()]

    modo = (modo_posicao or "ou").strip().lower()

    for jogador in jogadores:
        if termo_nome and termo_nome not in (jogador.nome or "").lower():
            continue

        if lista_posicoes:
            if modo == "e":
                if not all(
                    jogador.posicoes.get(pos, 0) >= familiaridade_posicao_min
                    for pos in lista_posicoes
                ):
                    continue
            else:
                if not any(
                    jogador.posicoes.get(pos, 0) >= familiaridade_posicao_min
                    for pos in lista_posicoes
                ):
                    continue

        if jogador.idade is None:
            if idade_max is not None or idade_min > 0:
                continue
        else:
            if idade_max is not None and jogador.idade > idade_max:
                continue
            if jogador.idade < idade_min:
                continue

        if salario_max is not None:
            sal = jogador.salario or 0
            if sal > salario_max:
                continue

        if valor_max is not None:
            val = jogador.valor_mercado or 0
            if val > valor_max:
                continue

        if atributos_minimos is not None:
            passou = True
            for atributo, min_valor in atributos_minimos.items():
                valor_atributo = jogador.atributos.get(atributo, 0)
                if valor_atributo < min_valor:
                    passou = False
                    break
            if not passou:
                continue

        filtrados.append(jogador)

    return filtrados


def rankear_por_score(
    jogadores: list[Jogador],
    posicao: str | None = None,
    posicoes: list[str] | tuple[str, ...] | None = None,
    modo_score: str = "max",
    prioridades: dict[str, int] | None = None,
    top_n: int = 20,
) -> list[tuple[Jogador, float]]:
    alvos_pos = resolver_posicoes_score(posicao, posicoes)
    resultado = []
    for jogador in jogadores:
        score = score_multi_posicao(jogador, alvos_pos, prioridades, modo_score)
        resultado.append((jogador, score))

    resultado.sort(key=lambda item: item[1], reverse=True)
    return resultado[:top_n]


def encontrar_oportunidades_livres(
    jogadores: list[Jogador],
    data_atual: date | None,
    meses: int = 6,
    score_min: float | None = None,
    numero_jogadores: int = 20,
    posicao: str | None = None,
    posicoes: list[str] | tuple[str, ...] | None = None,
    modo_score: str = "max",
    prioridades: dict[str, int] | None = None,
    incluir_jogadores_livres: bool = True,
) -> list[tuple[Jogador, float]]:
    alvos_pos = resolver_posicoes_score(posicao, posicoes)
    resultado = []

    for jogador in jogadores:
        sem_clube = incluir_jogadores_livres and (jogador.fim_contrato is None or jogador.clube == "Sem Clube")
        a_terminar = (
            jogador.contrato_a_terminar(data_atual, meses)
            if data_atual is not None
            else False
        )
        if not (sem_clube or a_terminar):
            continue

        score = score_multi_posicao(jogador, alvos_pos, prioridades, modo_score)

        if (score_min is not None) and score < score_min:
            continue

        resultado.append((jogador, score))

    resultado.sort(key=lambda item: item[1], reverse=True)
    return resultado[:numero_jogadores]


def score_multi_posicao(
    jogador: Jogador,
    posicoes: list[str] | tuple[str, ...] | None,
    prioridades: dict[str, int] | None = None,
    modo_score: str = "max",  # "max" | "avg" | "first"
) -> float:
    if not posicoes:
        return jogador.calcular_score(None, prioridades)

    limpas = [p.strip().lower() for p in posicoes if p and p.strip()]
    if not limpas:
        return jogador.calcular_score(None, prioridades)

    modo = (modo_score or "max").strip().lower()
    if modo == "first":
        return jogador.calcular_score(limpas[0], prioridades)

    scores = [jogador.calcular_score(p, prioridades) for p in limpas]
    if modo == "avg":
        return sum(scores) / len(scores)
    return max(scores)


def resolver_posicoes_score(
    posicao: str | None,
    posicoes: list[str] | tuple[str, ...] | None,
) -> list[str] | None:
    if posicoes:
        limpas = [p.strip().lower() for p in posicoes if p and p.strip()]
        if limpas:
            return limpas
    if posicao and posicao.strip():
        return [posicao.strip().lower()]
    return None
