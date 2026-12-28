# ==========================================
# FM27 Scouting Tool
# Made by Rodrigo Pinto (© 2026)
# ==========================================


from models import Jogador
import csv
from idiomas import t


def mostrar_tabela_resultados(resultados: list[tuple[Jogador, float]]):
    cabecalho = (
        f"{'NOME':<22} | {'POS':<10} | {'IDADE':>5} | "
        f"{'CLUBE':<18} | {'VALOR':>10} | {'SALÁRIO':>10} | {'CONTRATO':<10} | {'SCORE':>6}"
    )
    print(cabecalho)
    print("-" * len(cabecalho))
    for jogador, score in resultados:
        melhores_pos = ", ".join(jogador.melhor_posicao()).upper()
        contrato = str(jogador.fim_contrato) if jogador.fim_contrato else "Livre"
        nome = (jogador.nome or "-")[:22]
        idade = str(jogador.idade) if jogador.idade is not None else "-"
        clube = (jogador.clube or "-")[:18]
        valor = str(jogador.valor_mercado) if jogador.valor_mercado is not None else "-"
        print(
            f"{nome:<22} | {melhores_pos:<10} | {idade:>5} | "
            f"{clube:<18} | {valor:>10} | {jogador.salario:>10} | {contrato:<10} | {score:>6.2f}"
        )


def exportar_shortlist_csv(
    resultados: list[tuple[Jogador, float]],
    caminho_ficheiro: str,
    idioma: str = "PT",
) -> None:
    with open(caminho_ficheiro, mode="w", newline="", encoding="utf-8-sig") as ficheiro:
        writer = csv.writer(ficheiro, delimiter=";")

        # Linha de cabeçalho
        writer.writerow([
            t("col_nome", idioma),
            t("col_pos", idioma),
            t("col_idade", idioma),
            t("col_clube", idioma),
            t("col_valor", idioma),
            t("col_salario", idioma),
            t("col_contrato", idioma),
            t("col_score", idioma),
        ])

        # Uma linha por jogador
        for jogador, score in resultados:
            melhores_pos = ", ".join(jogador.melhor_posicao()).upper()
            contrato = str(jogador.fim_contrato) if jogador.fim_contrato else t("livre", idioma)
            clube = jogador.clube
            if clube == "Sem Clube" and idioma == "EN":
                clube = "Free Agent"
            writer.writerow([
                jogador.nome or "-",
                melhores_pos,
                jogador.idade if jogador.idade is not None else "",
                clube,
                jogador.valor_mercado if jogador.valor_mercado is not None else "",
                jogador.salario,
                contrato,
                round(score, 2),
            ])
