from models import Jogador 

def mostrar_tabela_resultados(resultados: list[tuple[Jogador, float]]):
    cabecalho = (
        f"{'NOME':<22} | {'POS':<10} | {'IDADE':>5} | "
        f"{'CLUBE':<18} | {'SALÁRIO':>10} | {'CONTRATO':<10} | {'SCORE':>6}"
    )
    print(cabecalho)
    print("-" * len(cabecalho))
    for jogador, score in resultados:
         melhores_pos = ", ".join(jogador.melhor_posicao()).upper()
         contrato = str(jogador.fim_contrato) if jogador.fim_contrato else "Livre"
         print(
            f"{jogador.nome[:22]:<22} | {melhores_pos:<10} | {jogador.idade:>5} | "
            f"{jogador.clube[:18]:<18} | {jogador.salario:>10} | {contrato:<10} | {score:>6.2f}"
        )
