# ==========================================
# FM27 Scouting Tool
# Made by Rodrigo Pinto (© 2026)
# ==========================================


from dataclasses import dataclass
from datetime import date
from typing import ClassVar

CATEGORIAS_ATRIBUTOS: dict[str, list[str]] = {
    "Técnicos": [
        "corners", "crossing", "dribbling", "finishing", "first_touch",
        "free_kick_taking", "heading", "long_shots", "long_throws",
        "marking", "passing", "penalty_taking", "tackling", "technique",
    ],
    "Mentais": [
        "aggression", "anticipation", "bravery", "composure", "concentration",
        "decisions", "determination", "flair", "leadership", "off_the_ball",
        "positioning", "teamwork", "vision", "work_rate",
    ],
    "Físicos": [
        "acceleration", "agility", "balance", "jumping_reach",
        "natural_fitness", "pace", "stamina", "strength",
    ],
    "Guarda-Redes": [
        "aerial_reach", "command_of_area", "communication", "eccentricity",
        "handling", "kicking", "one_on_ones", "punching",
        "reflexes", "rushing_out", "throwing",
    ],
}


@dataclass
class Jogador:
    uid: int
    nome: str
    idade: int
    clube: str
    salario: int
    valor_mercado: int | None
    fim_contrato: date | None
    posicoes: dict[str, int]
    atributos: dict[str, float]
    potencial: int | None = None
    capacidade_atual: int | None = None
    posicoes_possiveis: ClassVar[list[str]] = ['gk', 'dc', 'dl', 'dr', 'wbl', 'wbr', 'dm', 'mc', 'ml', 'mr', 'aml', 'amc', 'amr', 'stc']
    nomes_atributos: ClassVar[list[str]] = [
    # Técnicos
    "corners", "crossing", "dribbling", "finishing", "first_touch", "free_kick_taking", "heading", "long_shots", "long_throws", 
    "marking", "passing", "penalty_taking", "tackling", "technique",
    # Mentais 
    "aggression", "anticipation", "bravery", "composure", "concentration", "decisions", "determination", "flair", "leadership", 
    "off_the_ball", "positioning", "teamwork", "vision", "work_rate", 
    # Físicos 
    "acceleration", "agility", "balance", "jumping_reach", "natural_fitness", "pace", "stamina", "strength",
    # Guarda-Redes
    "aerial_reach", "command_of_area", "communication", "eccentricity", "handling", "kicking", "one_on_ones", 
    "punching", "reflexes", "rushing_out", "throwing",
]
    ATRIBUTOS_BASE_POSICAO: ClassVar[dict[str, list[str]]] = {
    "gk": [
        "aerial_reach", "command_of_area", "communication", "handling",
        "kicking", "one_on_ones", "reflexes", "concentration", "decisions", "positioning",
    ],
    "dc": [
        "heading", "marking", "tackling", "anticipation", "concentration",
        "decisions", "positioning", "jumping_reach", "strength",
    ],
    "dl": [
        "crossing", "dribbling", "marking", "tackling", "anticipation",
        "concentration", "decisions", "positioning", "pace", "stamina",
    ],
    "dr": [
        "crossing", "dribbling", "marking", "tackling", "anticipation",
        "concentration", "decisions", "positioning", "pace", "stamina",
    ],
    "wbl": [
        "crossing", "dribbling", "first_touch", "passing", "tackling",
        "decisions", "off_the_ball", "work_rate", "acceleration", "stamina",
    ],
    "wbr": [
        "crossing", "dribbling", "first_touch", "passing", "tackling",
        "decisions", "off_the_ball", "work_rate", "acceleration", "stamina",
    ],
    "dm": [
        "first_touch", "marking", "passing", "tackling", "anticipation",
        "concentration", "decisions", "positioning", "teamwork", "work_rate",
    ],
    "mc": [
        "first_touch", "passing", "technique", "anticipation", "decisions",
        "off_the_ball", "teamwork", "vision", "work_rate", "stamina",
    ],
    "ml": [
        "crossing", "dribbling", "first_touch", "passing", "technique",
        "decisions", "off_the_ball", "work_rate", "pace", "stamina",
    ],
    "mr": [
        "crossing", "dribbling", "first_touch", "passing", "technique",
        "decisions", "off_the_ball", "work_rate", "pace", "stamina",
    ],
    "amc": [
        "dribbling", "finishing", "first_touch", "passing", "technique",
        "anticipation", "composure", "decisions", "off_the_ball", "vision",
    ],
    "aml": [
        "crossing", "dribbling", "finishing", "first_touch", "technique",
        "composure", "decisions", "off_the_ball", "acceleration", "pace",
    ],
    "amr": [
        "crossing", "dribbling", "finishing", "first_touch", "technique",
        "composure", "decisions", "off_the_ball", "acceleration", "pace",
    ],
    "stc": [
        "dribbling", "finishing", "first_touch", "heading", "anticipation",
        "composure", "decisions", "off_the_ball", "acceleration", "pace",
    ],
}



    @classmethod
    def from_fmsave(cls, jogador):
        id = jogador.uid
        nome = jogador.name
        idade = jogador.age
        if jogador.contract is not None and jogador.contract.club_name is not None:
            clube = jogador.contract.club_name
            salario = round((jogador.contract.wage or 0) * 52 / 12)

            fim_contrato = jogador.contract.end
        else:
            clube = "Sem Clube"
            salario = 0
            fim_contrato = None

        posicoes = {}
        for posicao in cls.posicoes_possiveis:
            posicoes[posicao] = getattr(jogador.positions, posicao, 0)

        atributos = {}
        for atributo in cls.nomes_atributos:
            atributos[atributo] = round(getattr(jogador.attributes, atributo, 0), 1)

        valor_mercado = getattr(jogador, "transfer_value", None)
        if valor_mercado is not None:
            valor_mercado = int(valor_mercado)

        ability = getattr(jogador, "ability", None)
        potencial = getattr(ability, "potential", None) if ability is not None else None
        capacidade_atual = getattr(ability, "current", None) if ability is not None else None


        return cls(
            uid=id,
            nome=nome,
            idade=idade,
            clube=clube,
            salario=salario,
            valor_mercado=valor_mercado,
            fim_contrato=fim_contrato,
            posicoes=posicoes,
            atributos=atributos,
            potencial=potencial,
            capacidade_atual=capacidade_atual
        )

    def contrato_a_terminar(self, data_atual: date, meses: int =6) -> bool:
        if self.fim_contrato is None:
            return False
        dias_restantes = (self.fim_contrato - data_atual).days
        if 0 <= dias_restantes <= (meses*30):
            return True
        else:
            return False

    def melhor_posicao(self):
        melhor = 0
        posicao_melhor= []
        for posicao, valor in self.posicoes.items():
            if valor > melhor:
                melhor = valor
                posicao_melhor.clear()
                posicao_melhor.append(posicao)
            elif valor == melhor and melhor > 0 :
                posicao_melhor.append(posicao)
        return posicao_melhor

    def calcular_score(self, posicao: str | None = None, prioridades: dict[str, int] | None = None ) -> float:
        if posicao is None and not prioridades:
            candidatas= self.melhor_posicao()
            if not candidatas:
                return 0.0
            return max(self.calcular_score(pos) for pos in candidatas)
        
        if prioridades is None:
            prioridades = {}

        soma_atributos=0
        numero_atributos=0
        if posicao is not None:
            for atributo in self.ATRIBUTOS_BASE_POSICAO.get(posicao.lower(), []):
                if atributo not in prioridades:
                    soma_atributos += self.atributos.get(atributo, 0.0)
                    numero_atributos += 1
    
        for atributo, prioridade in prioridades.items():
            soma_atributos += prioridade * self.atributos.get(atributo, 0.0)
            numero_atributos += prioridade

        if numero_atributos == 0:
            return 0.0
        score = soma_atributos / numero_atributos
        return round(score, 2)
