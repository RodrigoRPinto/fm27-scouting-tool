# ==========================================
# FM27 Scouting Tool
# Made by Rodrigo Pinto (© 2026)
# ==========================================

from pathlib import Path
import sys
from tkinter import filedialog, messagebox, ttk
import threading
import customtkinter as ctk
from PIL import Image

from loader import carregar_save
from models import Jogador, CATEGORIAS_ATRIBUTOS
from scouting import filtrar_jogadores, rankear_por_score, encontrar_oportunidades_livres
from exportacao import exportar_shortlist_csv
from idiomas import t, traduzir_categoria, traduzir_atributo

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

# --- PALETA BORDEAUX / CARVÃO ---
BG_APP = "#0f1412"
BG_CARD = "#171c1e"
BG_CARD_ALT = "#20272a"
BORDER_SUBTLE = "#3b2328"
ACCENT_RED = "#991b1b"
ACCENT_RED_HOVER = "#7f1d1d"
ACCENT_CRIMSON = "#dc2626"
ACCENT_CRIMSON_HOVER = "#b91c1c"
ACCENT_SLATE = "#334155"
ACCENT_SLATE_HOVER = "#475569"
ACCENT_BLUE = "#2563eb"
ACCENT_BLUE_HOVER = "#1d4ed8"
ACCENT_PURPLE = "#4f46e5"
ACCENT_PURPLE_HOVER = "#4338ca"
TEXT_MUTED = "#9ca3af"
TEXT_BRIGHT = "#f8fafc"

# Mapeamento entre código interno (models/fmsave) e sigla PT pedida
POS_INTERNA_PARA_PT: dict[str, str] = {
    "gk": "GR",
    "dc": "DC",
    "dl": "DE",
    "dr": "DD",
    "wbl": "ALA E",
    "wbr": "ALA D",
    "dm": "MD",
    "mc": "MC",
    "ml": "ME",
    "mr": "MD",
    "aml": "MOE",
    "amc": "MO",
    "amr": "MOD",
    "stc": "PL",
}

POS_INTERNA_PARA_EN: dict[str, str] = {
    "gk": "GK",
    "dc": "CB",
    "dl": "LB",
    "dr": "RB",
    "wbl": "WB L",
    "wbr": "WB R",
    "dm": "DM",
    "mc": "CM",
    "ml": "LM",
    "mr": "RM",
    "aml": "AML",
    "amc": "AMC",
    "amr": "AMR",
    "stc": "ST",
}

CAMPINHO_POSICOES: dict[str, tuple[float, float]] = {
    "stc": (0.50, 0.10),
    "aml": (0.18, 0.25),
    "amc": (0.50, 0.27),
    "amr": (0.82, 0.25),
    "ml": (0.14, 0.47),
    "mc": (0.50, 0.48),
    "mr": (0.86, 0.47),
    "wbl": (0.16, 0.62),
    "dm": (0.50, 0.64),
    "wbr": (0.84, 0.62),
    "dl": (0.18, 0.78),
    "dc": (0.50, 0.80),
    "dr": (0.82, 0.78),
    "gk": (0.50, 0.92),
}


def base_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def sigla_posicao(pos_interna: str, idioma: str = "PT") -> str:
    chave = pos_interna.lower()
    if idioma == "EN":
        return POS_INTERNA_PARA_EN.get(chave, chave.upper())
    return POS_INTERNA_PARA_PT.get(chave, chave.upper())


def formatar_salario(valor: int | None, idioma: str = "PT") -> str:
    if not valor:
        return "-"
    sufixo = "/mês" if idioma == "PT" else "/mo"
    if valor >= 1_000_000:
        return f"{valor / 1_000_000:.1f}M{sufixo}"
    if valor >= 1_000:
        return f"{valor / 1_000:.1f}k{sufixo}"
    return f"{valor}{sufixo}"


def formatar_valor_mercado(valor: int | None) -> str:
    if not valor:
        return "-"
    if valor >= 1_000_000:
        return f"{valor / 1_000_000:.1f}M"
    if valor >= 1_000:
        return f"{valor / 1_000:.0f}k"
    return str(valor)


def formatar_contrato_inteiro(fim_contrato, idioma: str = "PT") -> str:
    if not fim_contrato:
        return t("livre", idioma)
    if hasattr(fim_contrato, "strftime"):
        return fim_contrato.strftime("%Y-%m-%d")
    return str(fim_contrato)


def cor_atributo(valor: float) -> str:
    if valor >= 16:
        return "#fca5a5"
    if valor >= 13:
        return "#f87171"
    if valor >= 10:
        return "#facc15"
    return "#9ca3af"


class JanelaSelecaoPosicoes(ctk.CTkToplevel):
    def __init__(self, master, posicoes_atuais: list[str], ao_aplicar, idioma: str = "PT"):
        super().__init__(master)
        self.idioma = idioma
        self.ao_aplicar = ao_aplicar
        self.title("Posições" if idioma == "PT" else "Positions")
        self.geometry("460x600")
        self.resizable(False, False)
        self.configure(fg_color=BG_APP)
        self.transient(master)
        self.grab_set()

        ctk.CTkLabel(
            self,
            text="Clica nas posições no campo:" if idioma == "PT" else "Click positions on the pitch:",
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT_BRIGHT,
        ).pack(pady=(12, 6))

        self.canvas = ctk.CTkCanvas(
            self,
            width=420,
            height=470,
            bg="#182722",
            highlightthickness=2,
            highlightbackground=BORDER_SUBTLE,
        )
        self.canvas.pack(padx=16, pady=4)
        self._desenhar_campo()

        atuais_set = {p.lower() for p in posicoes_atuais}
        self.selecionadas: set[str] = {
            p.lower() for p in CAMPINHO_POSICOES if p.lower() in atuais_set
        }
        self.botoes_pos: dict[str, ctk.CTkButton] = {}

        for pos_interna, (rx, ry) in CAMPINHO_POSICOES.items():
            texto = sigla_posicao(pos_interna, idioma)
            btn = ctk.CTkButton(
                self.canvas,
                text=texto,
                width=58,
                height=28,
                corner_radius=14,
                font=("Segoe UI", 10, "bold"),
                command=lambda p=pos_interna: self._toggle_posicao(p),
            )
            self.canvas.create_window(int(rx * 420), int(ry * 470), window=btn)
            self.botoes_pos[pos_interna] = btn

        self._atualizar_cores_botoes()

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=16, pady=(8, 12))

        ctk.CTkButton(
            barra,
            text="Limpar" if idioma == "PT" else "Clear",
            fg_color=ACCENT_SLATE,
            hover_color=ACCENT_SLATE_HOVER,
            width=110,
            command=self._limpar,
        ).pack(side="left")

        ctk.CTkButton(
            barra,
            text=t("aplicar", idioma),
            fg_color=ACCENT_RED,
            hover_color=ACCENT_RED_HOVER,
            width=110,
            command=self._aplicar,
        ).pack(side="right")

    def _desenhar_campo(self):
        c = self.canvas
        cor_linha = "#94a3b8"
        c.create_rectangle(14, 14, 406, 456, outline=cor_linha, width=2)
        c.create_line(14, 235, 406, 235, fill=cor_linha, width=2)
        c.create_oval(165, 190, 255, 280, outline=cor_linha, width=2)
        c.create_rectangle(95, 14, 325, 95, outline=cor_linha, width=2)
        c.create_rectangle(95, 375, 325, 456, outline=cor_linha, width=2)
        c.create_rectangle(155, 14, 265, 46, outline=cor_linha, width=1.5)
        c.create_rectangle(155, 424, 265, 456, outline=cor_linha, width=1.5)

    def _toggle_posicao(self, pos_interna: str):
        if pos_interna in self.selecionadas:
            self.selecionadas.remove(pos_interna)
        else:
            self.selecionadas.add(pos_interna)
        self._atualizar_cores_botoes()

    def _atualizar_cores_botoes(self):
        for pos in CAMPINHO_POSICOES:
            ativa = pos in self.selecionadas
            self.botoes_pos[pos].configure(
                fg_color=ACCENT_RED if ativa else "#1e293b",
                hover_color=ACCENT_RED_HOVER if ativa else "#334155",
                border_width=2 if ativa else 1,
                border_color="#fecaca" if ativa else "#64748b",
            )

    def _limpar(self):
        self.selecionadas.clear()
        self._atualizar_cores_botoes()

    def _aplicar(self):
        ordenada = [p for p in CAMPINHO_POSICOES if p in self.selecionadas]
        self.ao_aplicar(ordenada)
        self.destroy()


class JanelaFichaJogador(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        jogador: Jogador,
        score: float,
        idioma: str = "PT",
        mostrar_ca: bool = False,
        mostrar_pa: bool = False,
    ):
        super().__init__(master)
        self.idioma = idioma
        nome = jogador.nome or "-"
        self.title(t("titulo_ficha", idioma, nome=nome))
        self.geometry("1040x700")
        self.minsize(920, 620)
        self.configure(fg_color=BG_APP)
        self.transient(master)

        # --- CABEÇALHO ---
        header = ctk.CTkFrame(
            self,
            fg_color=BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE,
        )
        header.pack(fill="x", padx=16, pady=(14, 8))

        topo = ctk.CTkFrame(header, fg_color="transparent")
        topo.pack(fill="x", padx=16, pady=(14, 8))

        # Esquerda: Nome + Clube / Idade / Contrato
        bloco_esq = ctk.CTkFrame(topo, fg_color="transparent")
        bloco_esq.pack(side="left", fill="x", expand=True)

        clube = jogador.clube or "-"
        if clube == "Sem Clube" and idioma == "EN":
            clube = "Free Agent"

        ctk.CTkLabel(
            bloco_esq,
            text=nome,
            font=("Segoe UI", 22, "bold"),
            text_color=TEXT_BRIGHT,
        ).pack(anchor="w")

        idade_txt = str(jogador.idade) if jogador.idade is not None else "-"
        sub_txt = (
            f"{clube}  •  {t('col_idade', idioma)}: {idade_txt}  •  "
            f"{t('col_valor', idioma)}: {formatar_valor_mercado(jogador.valor_mercado)}  •  "
            f"{t('col_salario', idioma)}: {formatar_salario(jogador.salario, idioma)}  •  "
            f"{t('col_contrato', idioma)}: {formatar_contrato_inteiro(jogador.fim_contrato, idioma)}"
        )
        ctk.CTkLabel(
            bloco_esq,
            text=sub_txt,
            font=("Segoe UI", 12),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", pady=(2, 0))

        # Direita: Score sempre visível; CA e PA só se habilitados
        bloco_dir = ctk.CTkFrame(topo, fg_color="transparent")
        bloco_dir.pack(side="right")

        self._criar_badge(
            bloco_dir,
            t("col_score", idioma).upper(),
            f"{score:.2f}",
            ACCENT_RED,
            "#ffffff",
        ).pack(side="left", padx=(0, 8 if (mostrar_ca or mostrar_pa) else 0))

        if mostrar_ca:
            ca_txt = str(jogador.capacidade_atual) if jogador.capacidade_atual is not None else "-"
            self._criar_badge(
                bloco_dir,
                t("col_ca", idioma).upper(),
                ca_txt,
                BG_CARD_ALT,
                "#fca5a5",
            ).pack(side="left", padx=(0, 8 if mostrar_pa else 0))

        if mostrar_pa:
            pa_txt = str(jogador.potencial) if jogador.potencial is not None else "-"
            self._criar_badge(
                bloco_dir,
                t("col_pa", idioma).upper(),
                pa_txt,
                BG_CARD_ALT,
                "#f8fafc",
            ).pack(side="left")

        # Linha de posições em pills
        pos_frame = ctk.CTkFrame(header, fg_color="transparent")
        pos_frame.pack(fill="x", padx=16, pady=(0, 12))

        ctk.CTkLabel(
            pos_frame,
            text=f"{t('col_pos', idioma)}:",
            font=("Segoe UI", 11, "bold"),
            text_color=TEXT_MUTED,
        ).pack(side="left", padx=(0, 8))

        pos_relevantes = sorted(
            [(sigla_posicao(p, idioma), v) for p, v in jogador.posicoes.items() if v > 10],
            key=lambda x: x[1],
            reverse=True,
        )
        if pos_relevantes:
            for sigla, fam in pos_relevantes[:8]:
                cor_pill = ACCENT_RED if fam >= 18 else ("#4a1d24" if fam >= 15 else BG_CARD_ALT)
                pill = ctk.CTkFrame(
                    pos_frame,
                    fg_color=cor_pill,
                    corner_radius=8,
                    border_width=1,
                    border_color=BORDER_SUBTLE,
                )
                pill.pack(side="left", padx=(0, 6))
                ctk.CTkLabel(
                    pill,
                    text=f"{sigla} ({fam})",
                    font=("Segoe UI", 11, "bold"),
                    text_color=TEXT_BRIGHT,
                ).pack(padx=9, pady=3)
        else:
            ctk.CTkLabel(
                pos_frame,
                text=t("sem_pos_relevante", idioma),
                font=("Segoe UI", 11),
                text_color=TEXT_MUTED,
            ).pack(side="left")

        # --- CORPO: 3 COLUNAS (Técnicos | Mentais | Físicos) ---
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        grid_cats = ctk.CTkFrame(scroll, fg_color="transparent")
        grid_cats.pack(fill="x", expand=True)
        for col in range(3):
            grid_cats.grid_columnconfigure(col, weight=1, uniform="cat")

        principais = ["Técnicos", "Mentais", "Físicos"]
        for col, cat in enumerate(principais):
            lista = CATEGORIAS_ATRIBUTOS.get(cat, [])
            self._criar_cartao_categoria(grid_cats, cat, lista, jogador, col=col)

        # Guarda-Redes em cartão abaixo (mais compacto)
        lista_gr = CATEGORIAS_ATRIBUTOS.get("Guarda-Redes", [])
        if lista_gr:
            eh_gr = jogador.posicoes.get("gk", 0) >= 15
            titulo_gr = (
                "Guarda-Redes"
                if eh_gr
                else ("Guarda-Redes (Opcional)" if idioma == "PT" else "Goalkeeping (Optional)")
            )
            cartao_gr = ctk.CTkFrame(
                scroll,
                fg_color=BG_CARD,
                corner_radius=12,
                border_width=1,
                border_color=BORDER_SUBTLE,
            )
            cartao_gr.pack(fill="x", padx=4, pady=(10, 4))

            ctk.CTkLabel(
                cartao_gr,
                text=traduzir_categoria("Guarda-Redes", idioma) if eh_gr else titulo_gr,
                font=("Segoe UI", 13, "bold"),
                text_color="#f87171",
            ).pack(anchor="w", padx=12, pady=(10, 4))

            g = ctk.CTkFrame(cartao_gr, fg_color="transparent")
            g.pack(fill="x", padx=12, pady=(0, 10))
            for i in range(3):
                g.grid_columnconfigure(i, weight=1, uniform="gr")

            for idx, attr in enumerate(lista_gr):
                r, c = divmod(idx, 3)
                val = jogador.atributos.get(attr, 0)
                self._criar_linha_atributo(g, traduzir_atributo(attr, idioma), val, row=r, col=c)

    def _criar_badge(self, parent, label: str, valor: str, fg_color: str, text_color: str):
        box = ctk.CTkFrame(
            parent,
            fg_color=fg_color,
            corner_radius=10,
            border_width=1,
            border_color=BORDER_SUBTLE,
            width=82,
            height=54,
        )
        box.pack_propagate(False)
        ctk.CTkLabel(box, text=label, font=("Segoe UI", 9, "bold"), text_color="#e5e7eb").pack(pady=(6, 0))
        ctk.CTkLabel(box, text=valor, font=("Segoe UI", 16, "bold"), text_color=text_color).pack(pady=(0, 4))
        return box

    def _criar_cartao_categoria(self, parent, categoria: str, lista_atributos: list[str], jogador: Jogador, col: int):
        card = ctk.CTkFrame(
            parent,
            fg_color=BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE,
        )
        card.grid(row=0, column=col, sticky="nsew", padx=4, pady=4)

        ctk.CTkLabel(
            card,
            text=traduzir_categoria(categoria, self.idioma),
            font=("Segoe UI", 13, "bold"),
            text_color="#f87171",
        ).pack(anchor="w", padx=12, pady=(10, 6))

        corpo = ctk.CTkFrame(card, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        corpo.grid_columnconfigure(0, weight=1)

        for idx, attr in enumerate(lista_atributos):
            val = jogador.atributos.get(attr, 0)
            self._criar_linha_atributo(corpo, traduzir_atributo(attr, self.idioma), val, row=idx, col=0)

    def _criar_linha_atributo(self, parent, nome_attr: str, val: float, row: int, col: int):
        linha = ctk.CTkFrame(parent, fg_color="transparent")
        linha.grid(row=row, column=col, sticky="ew", padx=4, pady=2)
        linha.grid_columnconfigure(0, weight=1)

        val_texto = str(int(val)) if float(val).is_integer() else f"{val:.1f}"
        cor = cor_atributo(val)

        ctk.CTkLabel(
            linha,
            text=nome_attr,
            font=("Segoe UI", 11),
            text_color=TEXT_BRIGHT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        barra = ctk.CTkProgressBar(
            linha,
            width=58,
            height=7,
            corner_radius=4,
            fg_color=BG_CARD_ALT,
            progress_color=cor,
        )
        barra.set(max(0.0, min(1.0, float(val) / 20.0)))
        barra.grid(row=0, column=1, padx=(8, 8), sticky="e")

        ctk.CTkLabel(
            linha,
            text=val_texto,
            width=26,
            font=("Segoe UI", 12, "bold"),
            text_color=cor,
            anchor="e",
        ).grid(row=0, column=2, sticky="e")


class JanelaAtributosEPrioridades(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        minimos_atuais: dict[str, float],
        prioridades_atuais: dict[str, int],
        ao_aplicar,
        idioma: str = "PT",
    ):
        super().__init__(master)
        self.idioma = idioma
        self.title(t("titulo_atributos", idioma))
        self.geometry("900x620")
        self.resizable(False, False)
        self.configure(fg_color=BG_APP)
        self.transient(master)
        self.grab_set()

        self.ao_aplicar = ao_aplicar
        self.entries_min: dict[str, ctk.CTkEntry] = {}
        self.menus_prio: dict[str, ctk.CTkOptionMenu] = {}

        self.opcoes_prioridade: dict[int, str] = {
            2: t("prio_2", idioma),
            3: t("prio_3", idioma),
        }

        ctk.CTkLabel(self, text=t("subtitulo_atributos", idioma), font=("Segoe UI", 13, "bold")).pack(
            pady=(12, 6)
        )

        scroll = ctk.CTkScrollableFrame(self, fg_color=BG_CARD)
        scroll.pack(fill="both", expand=True, padx=15, pady=8)

        lista_opcoes_prio = ["-"] + list(self.opcoes_prioridade.values())

        for categoria, lista_atributos in CATEGORIAS_ATRIBUTOS.items():
            ctk.CTkLabel(
                scroll,
                text=traduzir_categoria(categoria, idioma),
                font=("Segoe UI", 13, "bold"),
                text_color="#f87171",
            ).pack(anchor="w", padx=8, pady=(10, 4))

            grid = ctk.CTkFrame(scroll, fg_color="transparent")
            grid.pack(fill="x", padx=8, pady=(0, 6))

            for idx, attr in enumerate(lista_atributos):
                linha = idx // 2
                coluna = (idx % 2) * 3

                nome_legivel = traduzir_atributo(attr, idioma)
                ctk.CTkLabel(grid, text=f"{nome_legivel}:", width=155, anchor="w").grid(
                    row=linha, column=coluna, padx=(4, 4), pady=4, sticky="w"
                )

                ent = ctk.CTkEntry(grid, width=55, placeholder_text=t("placeholder_min", idioma))
                if attr in minimos_atuais:
                    val = minimos_atuais[attr]
                    ent.insert(0, str(int(val)) if float(val).is_integer() else str(val))
                ent.grid(row=linha, column=coluna + 1, padx=(0, 6), pady=4)
                self.entries_min[attr] = ent

                menu = ctk.CTkOptionMenu(grid, values=lista_opcoes_prio, width=165)
                if attr in prioridades_atuais and int(prioridades_atuais[attr]) in self.opcoes_prioridade:
                    menu.set(self.opcoes_prioridade[int(prioridades_atuais[attr])])
                else:
                    menu.set("-")
                menu.grid(row=linha, column=coluna + 2, padx=(0, 20), pady=4, sticky="w")
                self.menus_prio[attr] = menu

        barra_botoes = ctk.CTkFrame(self, fg_color="transparent")
        barra_botoes.pack(fill="x", padx=15, pady=(6, 12))

        ctk.CTkButton(
            barra_botoes,
            text=t("limpar_tudo", idioma),
            fg_color=ACCENT_SLATE,
            hover_color=ACCENT_SLATE_HOVER,
            width=120,
            command=self._limpar,
        ).pack(side="left")

        ctk.CTkButton(
            barra_botoes,
            text=t("aplicar", idioma),
            fg_color=ACCENT_RED,
            hover_color=ACCENT_RED_HOVER,
            width=120,
            command=self._aplicar,
        ).pack(side="right")

    def _limpar(self):
        for ent in self.entries_min.values():
            ent.delete(0, "end")
        for menu in self.menus_prio.values():
            menu.set("-")

    def _aplicar(self):
        atributos_min: dict[str, float] = {}
        prioridades: dict[str, int] = {}

        for attr, ent in self.entries_min.items():
            texto = ent.get().strip().replace(",", ".")
            if texto != "":
                try:
                    atributos_min[attr] = float(texto)
                except ValueError:
                    nome = traduzir_atributo(attr, self.idioma)
                    msg = (
                        f"O valor mínimo de '{nome}' tem de ser um número."
                        if self.idioma == "PT"
                        else f"The minimum value for '{nome}' must be a number."
                    )
                    messagebox.showerror(
                        "Valor inválido" if self.idioma == "PT" else "Invalid value",
                        msg,
                        parent=self,
                    )
                    return

        for attr, menu in self.menus_prio.items():
            selecionado = menu.get()
            if selecionado != "-":
                prioridades[attr] = int(selecionado.split(" - ")[0])

        self.ao_aplicar(atributos_min, prioridades)
        self.destroy()


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("FM27 Scouting Tool — Made by Rodrigo Pinto")
        self.geometry("1400x780")
        self.minsize(1060, 640)
        self.configure(fg_color=BG_APP)

        self._bg_img_original: Image.Image | None = None
        self._bg_ctk_image: ctk.CTkImage | None = None
        self._bg_ultimo_tamanho: tuple[int, int] = (0, 0)
        self._bg_resize_id: str | None = None
        self.lbl_bg: ctk.CTkLabel | None = None
        self._aplicar_fundo_futebol()

        self.idioma: str = "PT"
        self.nome_save_atual: str | None = None
        self.data_jogo = None
        self.plantel: list[Jogador] = []
        self.resultados_atuais: list[tuple[Jogador, float]] = []
        self.atributos_minimos: dict[str, float] = {}
        self.prioridades: dict[str, int] = {}
        self.posicoes_selecionadas: list[str] = []
        self.modo_posicao: str = "ou"  # "ou" | "e"
        self.ordem_coluna: str | None = None
        self.ordem_reversa: bool = False
        self.titulos_colunas: dict[str, str] = {}
        self._ultimo_resize_id: str | None = None

        self.mostrar_ca_var = ctk.BooleanVar(value=False)
        self.mostrar_pa_var = ctk.BooleanVar(value=False)

        self._construir_barra_topo()
        self._construir_painel_filtros()
        self._construir_tabela()

        self.rodape_frame = ctk.CTkFrame(
            self,
            fg_color=BG_CARD,
            corner_radius=10,
            border_width=1,
            border_color=BORDER_SUBTLE,
        )
        self.rodape_frame.pack(side="bottom", padx=16, pady=(0, 10))

        self.lbl_rodape = ctk.CTkLabel(
            self.rodape_frame,
            text="Made by Rodrigo Pinto  •  © 2026  •  FM27 Scouting Tool",
            font=("Segoe UI", 11),
            text_color=TEXT_MUTED,
        )
        self.lbl_rodape.pack(padx=14, pady=4)

        self.bind("<Return>", self._ao_carregar_enter)
        self.bind("<Configure>", self._agendar_ajuste_janela, add="+")

    def _aplicar_fundo_futebol(self):
        caminho_bg = base_dir() / "assets" / "bg_pitch.png"
        if not caminho_bg.exists():
            return
        try:
            img = Image.open(caminho_bg).convert("RGBA")
            self._bg_img_original = img
            largura = max(1400, self.winfo_reqwidth())
            altura = max(780, self.winfo_reqheight())
            self._bg_ctk_image = ctk.CTkImage(light_image=img, dark_image=img, size=(largura, altura))
            self._bg_ultimo_tamanho = (largura, altura)
            self.lbl_bg = ctk.CTkLabel(self, text="", image=self._bg_ctk_image)
            self.lbl_bg.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.lbl_bg.lower()
        except Exception:
            self._bg_img_original = None
            self._bg_ctk_image = None
            self.lbl_bg = None

    def _agendar_ajuste_janela(self, event):
        if event.widget is not self:
            return
        if self._bg_img_original is None or self.lbl_bg is None:
            return
        if self._bg_resize_id is not None:
            self.after_cancel(self._bg_resize_id)
        self._bg_resize_id = self.after(120, self._atualizar_tamanho_fundo)

    def _atualizar_tamanho_fundo(self):
        self._bg_resize_id = None
        if self._bg_img_original is None or self.lbl_bg is None:
            return
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return
        ultimo_w, ultimo_h = self._bg_ultimo_tamanho
        if abs(w - ultimo_w) < 40 and abs(h - ultimo_h) < 40:
            return
        self._bg_ctk_image = ctk.CTkImage(
            light_image=self._bg_img_original,
            dark_image=self._bg_img_original,
            size=(w, h),
        )
        self._bg_ultimo_tamanho = (w, h)
        self.lbl_bg.configure(image=self._bg_ctk_image)
        self.lbl_bg.lower()

    def _ao_carregar_enter(self, event):
        if event.widget.winfo_toplevel() is self:
            self.pesquisar()

    def _construir_barra_topo(self):
        barra_topo = ctk.CTkFrame(
            self,
            fg_color=BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE,
        )
        barra_topo.pack(fill="x", padx=16, pady=(14, 8))

        self.btn_carregar = ctk.CTkButton(
            barra_topo,
            text=t("carregar_save", self.idioma),
            fg_color=ACCENT_RED,
            hover_color=ACCENT_RED_HOVER,
            corner_radius=8,
            height=36,
            font=("Segoe UI", 13, "bold"),
            command=self.selecionar_save,
        )
        self.btn_carregar.pack(side="left", padx=(12, 10), pady=10)

        self.pill_estado = ctk.CTkFrame(
            barra_topo,
            fg_color=BG_CARD_ALT,
            corner_radius=8,
            border_width=1,
            border_color=BORDER_SUBTLE,
        )
        self.pill_estado.pack(side="left", padx=4, pady=10)

        self.lbl_estado = ctk.CTkLabel(
            self.pill_estado,
            text=t("sem_save", self.idioma),
            font=("Segoe UI", 12),
            text_color=TEXT_BRIGHT,
        )
        self.lbl_estado.pack(padx=14, pady=6)

        self.seletor_idioma = ctk.CTkSegmentedButton(
            barra_topo,
            values=["PT", "EN"],
            width=96,
            height=32,
            selected_color=ACCENT_RED,
            selected_hover_color=ACCENT_RED_HOVER,
            command=self.mudar_idioma,
        )
        self.seletor_idioma.set(self.idioma)
        self.seletor_idioma.pack(side="right", padx=12, pady=10)

    def _texto_btn_posicoes(self) -> str:
        n = len(self.posicoes_selecionadas)
        if n == 0:
            return t("todas", self.idioma)
        if n <= 3:
            return ", ".join(sigla_posicao(p, self.idioma) for p in self.posicoes_selecionadas)
        return t("posicoes_selecionadas", self.idioma, n=n)

    def _ao_mudar_modo_posicao(self, valor: str):
        self.modo_posicao = "e" if valor in ("E", "AND") else "ou"

    def _abrir_selecao_posicoes(self):
        JanelaSelecaoPosicoes(
            self,
            self.posicoes_selecionadas,
            self._posicoes_aplicadas,
            self.idioma,
        )

    def _posicoes_aplicadas(self, selecionadas: list[str]):
        self.posicoes_selecionadas = selecionadas
        self.btn_posicoes.configure(text=self._texto_btn_posicoes())

    def _construir_painel_filtros(self):
        painel = ctk.CTkFrame(
            self,
            fg_color=BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE,
        )
        painel.pack(fill="x", padx=16, pady=6)

        self.lbl_painel = ctk.CTkLabel(
            painel,
            text="Painel de Procura & Scouting" if self.idioma == "PT" else "Search & Scouting Panel",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXT_BRIGHT,
        )
        self.lbl_painel.pack(anchor="w", padx=14, pady=(10, 4))

        frame_filtros = ctk.CTkFrame(painel, fg_color="transparent")
        frame_filtros.pack(fill="x", padx=10, pady=(0, 4))

        # Linha 1
        self.lbl_nome = ctk.CTkLabel(frame_filtros, text=t("nome", self.idioma), text_color=TEXT_MUTED)
        self.lbl_nome.grid(row=0, column=0, padx=(6, 4), pady=8, sticky="w")
        self.ent_nome = ctk.CTkEntry(frame_filtros, width=130, fg_color=BG_CARD_ALT, placeholder_text="Ex: Yamal")
        self.ent_nome.grid(row=0, column=1, padx=(0, 10), pady=8)

        self.lbl_posicao = ctk.CTkLabel(frame_filtros, text=t("posicao", self.idioma), text_color=TEXT_MUTED)
        self.lbl_posicao.grid(row=0, column=2, padx=(0, 4), pady=8, sticky="w")

        frame_pos = ctk.CTkFrame(frame_filtros, fg_color="transparent")
        frame_pos.grid(row=0, column=3, columnspan=2, padx=(0, 10), pady=8, sticky="w")

        self.btn_posicoes = ctk.CTkButton(
            frame_pos,
            text=self._texto_btn_posicoes(),
            width=142,
            fg_color=BG_CARD_ALT,
            hover_color="#2a3236",
            border_width=1,
            border_color=BORDER_SUBTLE,
            command=self._abrir_selecao_posicoes,
        )
        self.btn_posicoes.pack(side="left", padx=(0, 6))

        self.seg_modo_pos = ctk.CTkSegmentedButton(
            frame_pos,
            values=[t("modo_pos_ou", self.idioma), t("modo_pos_e", self.idioma)],
            width=74,
            selected_color=ACCENT_BLUE,
            selected_hover_color=ACCENT_BLUE_HOVER,
            command=self._ao_mudar_modo_posicao,
        )
        self.seg_modo_pos.set(t("modo_pos_ou", self.idioma))
        self.seg_modo_pos.pack(side="left")

        self.lbl_idade = ctk.CTkLabel(frame_filtros, text=t("idade", self.idioma), text_color=TEXT_MUTED)
        self.lbl_idade.grid(row=0, column=5, padx=(0, 4), pady=8, sticky="w")
        frame_idade = ctk.CTkFrame(frame_filtros, fg_color="transparent")
        frame_idade.grid(row=0, column=6, padx=(0, 10), pady=8)
        self.ent_idade_min = ctk.CTkEntry(frame_idade, width=42, fg_color=BG_CARD_ALT, placeholder_text="0")
        self.ent_idade_min.pack(side="left")
        ctk.CTkLabel(frame_idade, text="-").pack(side="left", padx=3)
        self.ent_idade_max = ctk.CTkEntry(
            frame_idade, width=44, fg_color=BG_CARD_ALT, placeholder_text=t("max", self.idioma)
        )
        self.ent_idade_max.pack(side="left")

        self.lbl_valor_max = ctk.CTkLabel(frame_filtros, text=t("valor_max", self.idioma), text_color=TEXT_MUTED)
        self.lbl_valor_max.grid(row=0, column=7, padx=(0, 4), pady=8, sticky="w")
        self.ent_valor_max = ctk.CTkEntry(
            frame_filtros, width=92, fg_color=BG_CARD_ALT, placeholder_text=t("sem_limite", self.idioma)
        )
        self.ent_valor_max.grid(row=0, column=8, padx=(0, 10), pady=8)

        self.lbl_salario_max = ctk.CTkLabel(frame_filtros, text=t("salario_max", self.idioma), text_color=TEXT_MUTED)
        self.lbl_salario_max.grid(row=0, column=9, padx=(0, 4), pady=8, sticky="w")
        self.ent_salario_max = ctk.CTkEntry(
            frame_filtros, width=88, fg_color=BG_CARD_ALT, placeholder_text=t("sem_limite", self.idioma)
        )
        self.ent_salario_max.grid(row=0, column=10, padx=(0, 10), pady=8)

        self.lbl_score_min = ctk.CTkLabel(frame_filtros, text=t("score_min", self.idioma), text_color=TEXT_MUTED)
        self.lbl_score_min.grid(row=0, column=11, padx=(0, 4), pady=8, sticky="w")
        self.ent_score_min = ctk.CTkEntry(frame_filtros, width=56, fg_color=BG_CARD_ALT, placeholder_text="Ex: 13")
        self.ent_score_min.grid(row=0, column=12, padx=(0, 10), pady=8)

        self.lbl_top = ctk.CTkLabel(frame_filtros, text=t("top", self.idioma), text_color=TEXT_MUTED)
        self.lbl_top.grid(row=0, column=13, padx=(0, 4), pady=8, sticky="w")
        self.ent_top_n = ctk.CTkEntry(frame_filtros, width=52, fg_color=BG_CARD_ALT)
        self.ent_top_n.insert(0, "50")
        self.ent_top_n.grid(row=0, column=14, padx=(0, 6), pady=8)

        # Linha 2
        self.btn_atributos = ctk.CTkButton(
            frame_filtros,
            text=t("atributos_prio", self.idioma, min=0, prio=0),
            fg_color=ACCENT_PURPLE,
            hover_color=ACCENT_PURPLE_HOVER,
            corner_radius=8,
            width=245,
            command=self.abrir_atributos_e_prioridades,
        )
        self.btn_atributos.grid(row=1, column=0, columnspan=4, padx=(6, 10), pady=(4, 12), sticky="w")

        frame_switches = ctk.CTkFrame(frame_filtros, fg_color="transparent")
        frame_switches.grid(row=1, column=4, columnspan=7, padx=(0, 10), pady=(4, 12), sticky="w")

        self.chk_livres = ctk.CTkSwitch(
            frame_switches,
            text=t("so_livres", self.idioma),
            progress_color=ACCENT_RED,
        )
        self.chk_livres.pack(side="left", padx=(0, 18))

        self.chk_mostrar_ca = ctk.CTkSwitch(
            frame_switches,
            text=t("mostrar_ca", self.idioma),
            variable=self.mostrar_ca_var,
            progress_color=ACCENT_RED,
            command=self._ao_alterar_colunas_ca_pa,
        )
        self.chk_mostrar_ca.pack(side="left", padx=(0, 16))

        self.chk_mostrar_pa = ctk.CTkSwitch(
            frame_switches,
            text=t("mostrar_pa", self.idioma),
            variable=self.mostrar_pa_var,
            progress_color=ACCENT_RED,
            command=self._ao_alterar_colunas_ca_pa,
        )
        self.chk_mostrar_pa.pack(side="left")

        self.btn_reset = ctk.CTkButton(
            frame_filtros,
            text=t("reset_filtros", self.idioma),
            width=108,
            fg_color=ACCENT_CRIMSON,
            hover_color=ACCENT_CRIMSON_HOVER,
            corner_radius=8,
            command=self.resetar_filtros,
        )
        self.btn_reset.grid(row=1, column=11, columnspan=2, padx=(0, 8), pady=(4, 12), sticky="e")

        self.btn_pesquisar = ctk.CTkButton(
            frame_filtros,
            text=t("pesquisar", self.idioma),
            width=108,
            fg_color=ACCENT_RED,
            hover_color=ACCENT_RED_HOVER,
            corner_radius=8,
            command=self.pesquisar,
        )
        self.btn_pesquisar.grid(row=1, column=13, padx=(0, 8), pady=(4, 12), sticky="e")

        self.btn_exportar = ctk.CTkButton(
            frame_filtros,
            text=t("exportar_csv", self.idioma),
            width=112,
            fg_color=BG_CARD_ALT,
            hover_color="#2a3236",
            border_width=1,
            border_color=BORDER_SUBTLE,
            corner_radius=8,
            command=self.exportar_csv,
        )
        self.btn_exportar.grid(row=1, column=14, padx=(0, 6), pady=(4, 12), sticky="e")

    def _construir_tabela(self):
        frame_tabela = ctk.CTkFrame(
            self,
            fg_color=BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE,
        )
        frame_tabela.pack(fill="both", expand=True, padx=16, pady=(6, 8))
        frame_tabela.grid_rowconfigure(0, weight=1)
        frame_tabela.grid_columnconfigure(0, weight=1)

        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure(
            "Treeview",
            background=BG_CARD,
            foreground=TEXT_BRIGHT,
            rowheight=30,
            fieldbackground=BG_CARD,
            borderwidth=0,
            font=("Segoe UI", 11),
        )
        estilo.configure(
            "Treeview.Heading",
            background="#2b161a",
            foreground="#fca5a5",
            font=("Segoe UI", 11, "bold"),
            borderwidth=0,
            relief="flat",
        )
        estilo.map(
            "Treeview",
            background=[("selected", ACCENT_RED)],
            foreground=[("selected", "#ffffff")],
        )

        colunas = ("nome", "pos", "idade", "clube", "valor", "salario", "contrato", "score", "ca", "pa")
        self.tabela = ttk.Treeview(frame_tabela, columns=colunas, show="headings")
        self.tabela.tag_configure("par", background="#171c1e")
        self.tabela.tag_configure("impar", background="#1d2326")

        self._definir_titulos_colunas()

        self._config_colunas = {
            "nome": (185, 120, "w", 2.0),
            "pos": (102, 78, "center", 0.8),
            "idade": (60, 52, "center", 0.4),
            "clube": (175, 110, "w", 1.8),
            "valor": (88, 70, "e", 0.7),
            "salario": (102, 82, "e", 0.8),
            "contrato": (115, 96, "center", 0.9),
            "score": (72, 60, "center", 0.6),
            "ca": (54, 46, "center", 0.4),
            "pa": (54, 46, "center", 0.4),
        }

        for col, (largura, min_largura, alinhamento, _) in self._config_colunas.items():
            self.tabela.heading(
                col,
                text=self.titulos_colunas[col],
                command=lambda c=col: self.ordenar_por_coluna(c),
            )
            self.tabela.column(col, width=largura, minwidth=min_largura, anchor=alinhamento, stretch=True)

        self._aplicar_visibilidade_colunas_ca_pa()

        self.tabela.bind("<Double-1>", self.abrir_ficha_jogador)
        self.tabela.bind("<Configure>", self._agendar_ajuste_colunas)

        scrollbar_y = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tabela.yview)
        scrollbar_x = ttk.Scrollbar(frame_tabela, orient="horizontal", command=self.tabela.xview)
        self.tabela.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        self.tabela.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        scrollbar_y.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=(8, 0))
        scrollbar_x.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(0, 8))

    def _agendar_ajuste_colunas(self, _event):
        if self._ultimo_resize_id is not None:
            self.after_cancel(self._ultimo_resize_id)
        self._ultimo_resize_id = self.after(40, self._ajustar_larguras_colunas)

    def _ajustar_larguras_colunas(self):
        self._ultimo_resize_id = None
        if not hasattr(self, "tabela"):
            return

        visiveis = list(self.tabela["displaycolumns"])
        if not visiveis:
            return

        largura_total = self.tabela.winfo_width()
        if largura_total <= 1:
            return

        bases = {c: self._config_colunas[c][0] for c in visiveis}
        minimos = {c: self._config_colunas[c][1] for c in visiveis}
        pesos = {c: self._config_colunas[c][3] for c in visiveis}

        soma_minimos = sum(minimos.values())
        soma_bases = sum(bases.values())

        if largura_total <= soma_minimos:
            for c in visiveis:
                self.tabela.column(c, width=minimos[c])
            return

        if largura_total <= soma_bases:
            excesso_reduzir = soma_bases - largura_total
            margens = {c: max(0, bases[c] - minimos[c]) for c in visiveis}
            total_margem = sum(margens.values()) or 1
            for c in visiveis:
                reducao = excesso_reduzir * (margens[c] / total_margem)
                self.tabela.column(c, width=max(minimos[c], int(bases[c] - reducao)))
            return

        extra = largura_total - soma_bases
        total_peso = sum(pesos.values()) or 1.0
        for c in visiveis:
            nova_largura = int(bases[c] + extra * (pesos[c] / total_peso))
            self.tabela.column(c, width=max(minimos[c], nova_largura))

    def _definir_titulos_colunas(self):
        self.titulos_colunas = {
            "nome": t("col_nome", self.idioma),
            "pos": t("col_pos", self.idioma),
            "idade": t("col_idade", self.idioma),
            "clube": t("col_clube", self.idioma),
            "valor": t("col_valor", self.idioma),
            "salario": t("col_salario", self.idioma),
            "contrato": t("col_contrato", self.idioma),
            "score": t("col_score", self.idioma),
            "ca": t("col_ca", self.idioma),
            "pa": t("col_pa", self.idioma),
        }

    def _aplicar_visibilidade_colunas_ca_pa(self):
        visiveis = ["nome", "pos", "idade", "clube", "valor", "salario", "contrato", "score"]
        if self.mostrar_ca_var.get():
            visiveis.append("ca")
        if self.mostrar_pa_var.get():
            visiveis.append("pa")
        self.tabela["displaycolumns"] = tuple(visiveis)
        self.after_idle(self._ajustar_larguras_colunas)

    def _ao_alterar_colunas_ca_pa(self):
        self._aplicar_visibilidade_colunas_ca_pa()
        if self.resultados_atuais:
            self._atualizar_tabela(self.resultados_atuais)

    def mudar_idioma(self, novo_idioma: str):
        if novo_idioma == self.idioma:
            return
        self.idioma = novo_idioma

        self.lbl_painel.configure(
            text="Painel de Procura & Scouting" if self.idioma == "PT" else "Search & Scouting Panel"
        )
        self.btn_carregar.configure(text=t("carregar_save", self.idioma))
        self.lbl_nome.configure(text=t("nome", self.idioma))
        self.lbl_posicao.configure(text=t("posicao", self.idioma))

        self.btn_posicoes.configure(text=self._texto_btn_posicoes())
        self.seg_modo_pos.configure(values=[t("modo_pos_ou", self.idioma), t("modo_pos_e", self.idioma)])
        self.seg_modo_pos.set(
            t("modo_pos_e", self.idioma) if self.modo_posicao == "e" else t("modo_pos_ou", self.idioma)
        )

        self.lbl_idade.configure(text=t("idade", self.idioma))
        self.ent_idade_max.configure(placeholder_text=t("max", self.idioma))
        self.lbl_valor_max.configure(text=t("valor_max", self.idioma))
        self.ent_valor_max.configure(placeholder_text=t("sem_limite", self.idioma))
        self.lbl_salario_max.configure(text=t("salario_max", self.idioma))
        self.ent_salario_max.configure(placeholder_text=t("sem_limite", self.idioma))
        self.lbl_score_min.configure(text=t("score_min", self.idioma))
        self.lbl_top.configure(text=t("top", self.idioma))

        self._atualizar_texto_btn_atributos()
        self.chk_livres.configure(text=t("so_livres", self.idioma))
        self.chk_mostrar_ca.configure(text=t("mostrar_ca", self.idioma))
        self.chk_mostrar_pa.configure(text=t("mostrar_pa", self.idioma))
        self.btn_reset.configure(text=t("reset_filtros", self.idioma))
        self.btn_pesquisar.configure(text=t("pesquisar", self.idioma))
        self.btn_exportar.configure(text=t("exportar_csv", self.idioma))

        self._definir_titulos_colunas()
        self._atualizar_cabecalhos_ordenacao()

        if self.resultados_atuais:
            self._atualizar_tabela(self.resultados_atuais)
            self.lbl_estado.configure(
                text=(
                    f"{t('data_jogo', self.idioma)}: {self.data_jogo}  |  "
                    f"{t('jogadores', self.idioma)}: {len(self.plantel)}  |  "
                    f"{t('resultados', self.idioma)}: {len(self.resultados_atuais)}"
                )
            )
        elif self.plantel:
            prefixo = f"{self.nome_save_atual}  |  " if self.nome_save_atual else ""
            self.lbl_estado.configure(
                text=(
                    f"{prefixo}{t('data_jogo', self.idioma)}: {self.data_jogo}  |  "
                    f"{t('jogadores', self.idioma)}: {len(self.plantel)}"
                )
            )
        else:
            self.lbl_estado.configure(text=t("sem_save", self.idioma))

    def _atualizar_cabecalhos_ordenacao(self):
        for col, texto_base in self.titulos_colunas.items():
            if col == self.ordem_coluna:
                seta = " ▼" if self.ordem_reversa else " ▲"
                self.tabela.heading(col, text=texto_base + seta)
            else:
                self.tabela.heading(col, text=texto_base)

    def abrir_ficha_jogador(self, _event):
        selecao = self.tabela.selection()
        if not selecao:
            return
        idx = self.tabela.index(selecao[0])
        if 0 <= idx < len(self.resultados_atuais):
            jogador, score = self.resultados_atuais[idx]
            JanelaFichaJogador(
                self,
                jogador,
                score,
                self.idioma,
                mostrar_ca=self.mostrar_ca_var.get(),
                mostrar_pa=self.mostrar_pa_var.get(),
            )

    def abrir_atributos_e_prioridades(self):
        JanelaAtributosEPrioridades(
            self,
            self.atributos_minimos,
            self.prioridades,
            self._atributos_e_prioridades_aplicados,
            self.idioma,
        )

    def _atributos_e_prioridades_aplicados(
        self,
        atributos_min: dict[str, float],
        prioridades: dict[str, int],
    ):
        self.atributos_minimos = atributos_min
        self.prioridades = prioridades
        self._atualizar_texto_btn_atributos()

    def _atualizar_texto_btn_atributos(self):
        self.btn_atributos.configure(
            text=t(
                "atributos_prio",
                self.idioma,
                min=len(self.atributos_minimos),
                prio=len(self.prioridades),
            )
        )

    def resetar_filtros(self):
        self.ent_nome.delete(0, "end")
        self.posicoes_selecionadas = []
        self.btn_posicoes.configure(text=self._texto_btn_posicoes())
        self.modo_posicao = "ou"
        self.seg_modo_pos.set(t("modo_pos_ou", self.idioma))

        self.ent_idade_min.delete(0, "end")
        self.ent_idade_max.delete(0, "end")
        self.ent_valor_max.delete(0, "end")
        self.ent_salario_max.delete(0, "end")
        self.ent_score_min.delete(0, "end")
        self.ent_top_n.delete(0, "end")
        self.ent_top_n.insert(0, "50")
        self.chk_livres.deselect()

        self.atributos_minimos = {}
        self.prioridades = {}
        self._atualizar_texto_btn_atributos()

        self.ordem_coluna = None
        self.ordem_reversa = False
        self._atualizar_cabecalhos_ordenacao()

        if self.plantel:
            self.lbl_estado.configure(
                text=(
                    f"{t('data_jogo', self.idioma)}: {self.data_jogo}  |  "
                    f"{t('jogadores', self.idioma)}: {len(self.plantel)}  |  "
                    f"{t('filtros_limpos', self.idioma)}"
                )
            )

    def selecionar_save(self):
        pasta_saves = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27" / "games"
        caminho = filedialog.askopenfilename(
            title="Selecionar save do FM27" if self.idioma == "PT" else "Select FM27 save",
            initialdir=pasta_saves if pasta_saves.exists() else Path.home(),
            filetypes=[("Saves FM27", "*.fm"), ("Todos os ficheiros", "*.*")],
        )
        if not caminho:
            return

        self.btn_carregar.configure(state="disabled", text=t("a_carregar", self.idioma))
        self.lbl_estado.configure(
            text=f"A ler {Path(caminho).name}..." if self.idioma == "PT" else f"Reading {Path(caminho).name}..."
        )
        threading.Thread(target=self._carregar_em_background, args=(caminho,), daemon=True).start()

    def _carregar_em_background(self, caminho: str):
        try:
            data_jogo, plantel = carregar_save(caminho)
            self.after(0, self._carregamento_concluido, Path(caminho).name, data_jogo, plantel)
        except Exception as erro:
            self.after(0, self._carregamento_erro, str(erro))

    def _carregamento_concluido(self, nome_ficheiro: str, data_jogo, plantel):
        self.nome_save_atual = nome_ficheiro
        self.data_jogo = data_jogo
        self.plantel = plantel
        self.btn_carregar.configure(state="normal", text=t("carregar_save", self.idioma))
        self.lbl_estado.configure(
            text=(
                f"{nome_ficheiro}  |  {t('data_jogo', self.idioma)}: {data_jogo}  |  "
                f"{t('jogadores', self.idioma)}: {len(plantel)}"
            )
        )

    def _carregamento_erro(self, mensagem: str):
        self.btn_carregar.configure(state="normal", text=t("carregar_save", self.idioma))
        self.lbl_estado.configure(text=t("erro_save", self.idioma))
        messagebox.showerror("Erro" if self.idioma == "PT" else "Error", f"{t('erro_save', self.idioma)}\n{mensagem}")

    def _ler_int_opcional(self, entry: ctk.CTkEntry, nome_campo: str) -> int | None:
        texto = entry.get().strip()
        if texto == "":
            return None
        try:
            return int(texto)
        except ValueError:
            raise ValueError(
                f"O campo '{nome_campo}' tem de ser um número inteiro."
                if self.idioma == "PT"
                else f"The field '{nome_campo}' must be an integer."
            )

    def _ler_float_opcional(self, entry: ctk.CTkEntry, nome_campo: str) -> float | None:
        texto = entry.get().strip().replace(",", ".")
        if texto == "":
            return None
        try:
            return float(texto)
        except ValueError:
            raise ValueError(
                f"O campo '{nome_campo}' tem de ser um número (ex: 13.5)."
                if self.idioma == "PT"
                else f"The field '{nome_campo}' must be a number (e.g. 13.5)."
            )

    def pesquisar(self):
        if not self.plantel:
            messagebox.showwarning(t("aviso", self.idioma), t("aviso_save", self.idioma))
            return

        try:
            nome_pesquisa = self.ent_nome.get().strip() or None
            idade_min = self._ler_int_opcional(self.ent_idade_min, "Idade mín" if self.idioma == "PT" else "Min age") or 0
            idade_max = self._ler_int_opcional(self.ent_idade_max, "Idade máx" if self.idioma == "PT" else "Max age")
            valor_max = self._ler_int_opcional(self.ent_valor_max, "Valor máx" if self.idioma == "PT" else "Max value")
            salario_max = self._ler_int_opcional(self.ent_salario_max, "Salário máx" if self.idioma == "PT" else "Max wage")
            score_min = self._ler_float_opcional(self.ent_score_min, "Score mín" if self.idioma == "PT" else "Min score")
            top_n = self._ler_int_opcional(self.ent_top_n, "Top") or 50

            posicoes_filtro = self.posicoes_selecionadas or None

            filtrados = filtrar_jogadores(
                self.plantel,
                posicoes_desejadas=posicoes_filtro,
                modo_posicao=self.modo_posicao,
                idade_min=idade_min,
                idade_max=idade_max,
                salario_max=salario_max,
                valor_max=valor_max,
                nome_pesquisa=nome_pesquisa,
                atributos_minimos=self.atributos_minimos or None,
            )

            if self.chk_livres.get() == 1:
                resultados = encontrar_oportunidades_livres(
                    filtrados,
                    data_atual=self.data_jogo,
                    score_min=score_min,
                    posicoes=posicoes_filtro,
                    modo_score="max",
                    prioridades=self.prioridades or None,
                    numero_jogadores=top_n,
                )
            else:
                resultados = rankear_por_score(
                    filtrados,
                    posicoes=posicoes_filtro,
                    modo_score="max",
                    prioridades=self.prioridades or None,
                    top_n=len(filtrados) if score_min is not None else top_n,
                )
                if score_min is not None:
                    resultados = [(j, s) for j, s in resultados if s >= score_min][:top_n]

            self.ordem_coluna = None
            self.ordem_reversa = False
            self._atualizar_cabecalhos_ordenacao()
            self.resultados_atuais = resultados
            self._atualizar_tabela(resultados)
            self.lbl_estado.configure(
                text=(
                    f"{t('data_jogo', self.idioma)}: {self.data_jogo}  |  "
                    f"{t('jogadores', self.idioma)}: {len(self.plantel)}  |  "
                    f"{t('resultados', self.idioma)}: {len(resultados)}"
                )
            )
        except ValueError as erro:
            messagebox.showerror("Valor inválido" if self.idioma == "PT" else "Invalid value", str(erro))
        except Exception as erro:
            messagebox.showerror("Erro na pesquisa" if self.idioma == "PT" else "Search error", str(erro))

    def ordenar_por_coluna(self, coluna: str):
        if not self.resultados_atuais:
            return

        if self.ordem_coluna == coluna:
            self.ordem_reversa = not self.ordem_reversa
        else:
            self.ordem_coluna = coluna
            self.ordem_reversa = False

        def chave(item: tuple[Jogador, float]):
            jogador, score = item
            if coluna == "nome":
                return (jogador.nome or "").lower()
            if coluna == "pos":
                return ", ".join(sigla_posicao(p, self.idioma) for p in jogador.melhor_posicao()).lower()
            if coluna == "idade":
                return jogador.idade if jogador.idade is not None else -1
            if coluna == "clube":
                return (jogador.clube or "").lower()
            if coluna == "valor":
                return jogador.valor_mercado or 0
            if coluna == "salario":
                return jogador.salario or 0
            if coluna == "contrato":
                return formatar_contrato_inteiro(jogador.fim_contrato, self.idioma)
            if coluna == "score":
                return score
            if coluna == "ca":
                return jogador.capacidade_atual if jogador.capacidade_atual is not None else -1
            if coluna == "pa":
                return jogador.potencial if jogador.potencial is not None else -1
            return 0

        self.resultados_atuais.sort(key=chave, reverse=self.ordem_reversa)
        self._atualizar_cabecalhos_ordenacao()
        self._atualizar_tabela(self.resultados_atuais)

    def _atualizar_tabela(self, resultados: list[tuple[Jogador, float]]):
        for item in self.tabela.get_children():
            self.tabela.delete(item)

        for idx, (jogador, score) in enumerate(resultados):
            melhores_pos = ", ".join(sigla_posicao(p, self.idioma) for p in jogador.melhor_posicao())
            contrato = formatar_contrato_inteiro(jogador.fim_contrato, self.idioma)
            clube = jogador.clube or "-"
            if clube == "Sem Clube" and self.idioma == "EN":
                clube = "Free Agent"
            tag = "par" if idx % 2 == 0 else "impar"
            self.tabela.insert(
                "",
                "end",
                tags=(tag,),
                values=(
                    jogador.nome or "-",
                    melhores_pos,
                    jogador.idade if jogador.idade is not None else "-",
                    clube,
                    formatar_valor_mercado(jogador.valor_mercado),
                    formatar_salario(jogador.salario, self.idioma),
                    contrato,
                    f"{score:.2f}",
                    jogador.capacidade_atual if jogador.capacidade_atual is not None else "-",
                    jogador.potencial if jogador.potencial is not None else "-",
                ),
            )

    def exportar_csv(self):
        if not self.resultados_atuais:
            messagebox.showwarning(t("aviso", self.idioma), t("aviso_exportar", self.idioma))
            return

        caminho = filedialog.asksaveasfilename(
            title="Guardar shortlist CSV" if self.idioma == "PT" else "Save shortlist CSV",
            defaultextension=".csv",
            filetypes=[("Ficheiros CSV", "*.csv")],
        )
        if not caminho:
            return

        try:
            exportar_shortlist_csv(self.resultados_atuais, caminho, self.idioma)
            messagebox.showinfo(
                t("sucesso", self.idioma),
                t("sucesso_csv", self.idioma, caminho=caminho),
            )
        except Exception as erro:
            messagebox.showerror("Erro" if self.idioma == "PT" else "Error", str(erro))


if __name__ == "__main__":
    app = App()
    app.mainloop()
