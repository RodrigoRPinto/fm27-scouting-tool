from models import Jogador
import csv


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

def exportar_shortlist_csv(resultados: list[tuple[Jogador, float]], caminho_ficheiro: str) -> None:
    with open(caminho_ficheiro, mode="w", newline="", encoding="utf-8-sig") as ficheiro:
        writer = csv.writer(ficheiro, delimiter=";")

        # Linha de cabeçalho
        writer.writerow(["Nome", "Posições", "Idade", "Clube", "Salário", "Fim de Contrato", "Score"])

        # Uma linha por jogador
        for jogador, score in resultados:
            melhores_pos = ", ".join(jogador.melhor_posicao()).upper()
            contrato = str(jogador.fim_contrato) if jogador.fim_contrato else "Livre"
            writer.writerow([
                jogador.nome,
                melhores_pos,
                jogador.idade,
                jogador.clube,
                jogador.salario,
                contrato,
                round(score, 2),
            ])
