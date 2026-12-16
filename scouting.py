from models import Jogador
from datetime import date

def filtrar_jogadores(jogadores: list[Jogador], posicao_desejada: str | None = None, familiaridade_posicao_min: int = 15, 
                      idade_max: int | None = None, idade_min: int = 0, salario_max : int | None = None, 
                      atributos_minimos: dict[str, float] | None = None) -> list[Jogador]:
    filtrados = []

    for jogador in jogadores:
        if posicao_desejada is not None:
            familiaridade = jogador.posicoes.get(posicao_desejada.lower(), 0)
            if familiaridade < familiaridade_posicao_min:
                continue

        if (idade_max is not None):
            if jogador.idade > idade_max:
                continue
        
        if jogador.idade < idade_min:
            continue

        if salario_max is not None:
            if jogador.salario > salario_max:
                continue

        if(atributos_minimos is not None):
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

def rankear_por_score(jogadores: list[Jogador], posicao: str | None = None, prioridades: dict[str, int] | None = None, 
                      top_n: int = 20 ) -> list[tuple[Jogador, float]]:
    resultado = []
    for jogador in jogadores:
        score = jogador.calcular_score(posicao, prioridades)
        resultado.append((jogador, score))

    resultado.sort(key=lambda item: item[1], reverse=True)
    return resultado[:top_n]
        
    
def encontrar_oportunidades_livres(jogadores: list[Jogador], data_atual: date, 
                                   meses: int = 6, score_min: float | None = None, numero_jogadores: int = 20, 
                                   posicao: str | None = None, prioridades: dict[str, int] | None = None,
                                   incluir_jogadores_livres: bool = True) -> list[tuple[Jogador, float]]:
    resultado = []

    for jogador in jogadores:
        sem_clube = incluir_jogadores_livres and (jogador.fim_contrato is None or jogador.clube == "Sem Clube")
        a_terminar = jogador.contrato_a_terminar(data_atual, meses)
        if not (sem_clube or a_terminar):
            continue

        score = jogador.calcular_score(posicao, prioridades)

        if (score_min is not None) and score < score_min:
            continue

        resultado.append((jogador, score))

    resultado.sort(key=lambda item: item[1], reverse = True)
    resultado= resultado[:numero_jogadores]
    return resultado
