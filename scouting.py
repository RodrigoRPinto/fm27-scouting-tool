from models import Jogador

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
        
    


