# FM27 Scouting Tool

Ferramenta desktop em Python para carregar saves (`.fm`) do **Football Manager 27**, filtrar jogadores, calcular scores multi-posição com prioridades, exportar shortlists em CSV e inspecionar fichas detalhadas — com suporte **PT / EN**.

## Funcionalidades

* **Carregamento em background:** lê saves `.fm` sem bloquear a interface (`loader.py` + `models.py`).
* **Filtros & Scouting avançado:** pesquisa por nome, posições (campinho interativo com modos **OU** / **E**), idade, valor de mercado, salário, score mínimo, top N, atributos mínimos, prioridades (`2 - Importante`, `3 - Essencial`) e filtro de jogadores livres / fim de contrato (`scouting.py`).
* **Tabela ordenável e responsiva:** ordenação por coluna, ajuste automático de larguras e colunas **CA / PA** opcionais.
* **Ficha do jogador (`JanelaFichaJogador`):** cabeçalho com badges de **Score** (sempre visível) e **CA / PA** (respeitando os interruptores da janela principal), pills de posições, grelha em 3 colunas (**Técnicos**, **Mentais**, **Físicos**) com barras de progresso e secção de **Guarda-Redes**.
* **Exportação CSV:** exporta os resultados atuais com delimitador `;` e codificação `utf-8-sig` (`exportacao.py`).
* **Bilingue (PT / EN):** alternância instantânea de rótulos, categorias e atributos (`idiomas.py`).

## Cálculo do Score

O score representa uma média ponderada (arredondada a 2 casas decimais) na escala de atributos do jogo (0–20) e adapta-se ao contexto da pesquisa:

* **Sem prioridades (e sem posição alvo):** avalia a(s) melhor(es) posição(ões) do jogador (`melhor_posicao()`) usando os atributos base dessa posição em `ATRIBUTOS_BASE_POSICAO`, devolvendo o score mais alto entre as candidatas.
* **Com posição(ões) filtrada(s) e sem prioridades:** calcula o score para cada posição pedida e agrega via `score_multi_posicao` (na UI atual, com `modo_score="max"`, ou seja, o melhor encaixe entre as posições selecionadas).
* **Com prioridades definidas (`2 - Importante`, `3 - Essencial`):**
  * Cada atributo prioritário entra com peso `prioridade` (multiplicado pelo valor do atributo e somado ao denominador).
  * Se houver também uma posição alvo, os atributos base dessa posição que **não** estejam em `prioridades` entram com peso `1`.
  * Se não houver atributos válidos (denominador igual a `0`), o score devolvido é `0.0`.


## Estrutura do projeto

* `main.py` — Interface gráfica (`customtkinter` + `ttk.Treeview`), janelas modais e lógica de fundo.
* `loader.py` — Abertura de saves via `fmsave` e conversão para `Jogador`.
* `models.py` — Dataclass `Jogador`, categorias e atributos base por posição.
* `scouting.py` — Filtragem, ranking e deteção de oportunidades livres / fim de contrato.
* `exportacao.py` — Saída de consola e exportação CSV.
* `idiomas.py` — Dicionários de tradução `PT` / `EN`.
* `assets/bg_pitch.png` — Imagem de fundo empacotável (com fallback automático para `BG_APP`).
* `FM27 Scouting Tool.spec` — Configuração de build do PyInstaller.

## Executar a partir do código-fonte (Windows / PowerShell)

1. Cria e ativa o ambiente virtual:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
2. Instala as dependências:
      ```powershell
      python -m pip install --upgrade pip
      python -m pip install -r requirements.txt
      ```
3. Garante a imagem de fundo em `assets/bg_pitch.png` (opcional; se faltar, a app usa `BG_APP`).
4. Arranca a aplicação:
      ```powershell
      python main.py
      ```

## Criar o executável (`.exe`)

1. Confirma que `assets/bg_pitch.png` está incluído em `datas` no ficheiro `FM27 Scouting Tool.spec`.
2. Gera o executável a partir do `.venv`:
   ```powershell
   python -m PyInstaller --clean --noconfirm "FM27 Scouting Tool.spec"

