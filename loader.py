# ==========================================
# FM27 Scouting Tool
# Made by Rodrigo Pinto (© 2026)
# ==========================================


from datetime import date
from pathlib import Path
import warnings
import fmsave

from models import Jogador

warnings.filterwarnings("ignore", category=fmsave.UnknownBuildWarning)


def carregar_save(caminho: str | Path) -> tuple[date, list[Jogador]]:
    with fmsave.open(Path(caminho)) as save:
        data_jogo = save.info.game_date
        jogadores = [Jogador.from_fmsave(j) for j in save.players()]

    return data_jogo, jogadores
