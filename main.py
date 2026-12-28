from pathlib import Path
from tkinter import filedialog, messagebox
import threading
import customtkinter as ctk

from loader import carregar_save

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("FM27 Scouting Tool")
        self.geometry("1100x700")
        self.minsize(900, 600)

        self.data_jogo = None
        self.plantel = []

        # Barra superior
        barra_topo = ctk.CTkFrame(self)
        barra_topo.pack(fill="x", padx=15, pady=15)

        self.btn_carregar = ctk.CTkButton(
            barra_topo,
            text="Carregar Save (.fm)",
            command=self.selecionar_save,
        )
        self.btn_carregar.pack(side="left", padx=10, pady=10)

        self.lbl_estado = ctk.CTkLabel(
            barra_topo,
            text="Nenhum save carregado.",
            font=("Segoe UI", 13),
        )
        self.lbl_estado.pack(side="left", padx=15)

    def selecionar_save(self):
        pasta_saves = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27" / "games"
        caminho = filedialog.askopenfilename(
            title="Selecionar save do FM27",
            initialdir=pasta_saves if pasta_saves.exists() else Path.home(),
            filetypes=[("Saves FM27", "*.fm"), ("Todos os ficheiros", "*.*")],
        )
        if not caminho:
            return

        self.btn_carregar.configure(state="disabled", text="A carregar...")
        self.lbl_estado.configure(text=f"A ler {Path(caminho).name}...")

        # Carrega numa thread separada para não bloquear a janela
        threading.Thread(target=self._carregar_em_background, args=(caminho,), daemon=True).start()

    def _carregar_em_background(self, caminho: str):
        try:
            data_jogo, plantel = carregar_save(caminho)
            self.after(0, self._carregamento_concluido, Path(caminho).name, data_jogo, plantel)
        except Exception as erro:
            self.after(0, self._carregamento_erro, str(erro))

    def _carregamento_concluido(self, nome_ficheiro: str, data_jogo, plantel):
        self.data_jogo = data_jogo
        self.plantel = plantel
        self.btn_carregar.configure(state="normal", text="Carregar Save (.fm)")
        self.lbl_estado.configure(
            text=f"{nome_ficheiro}  |  Data no jogo: {data_jogo}  |  Jogadores: {len(plantel)}"
        )

    def _carregamento_erro(self, mensagem: str):
        self.btn_carregar.configure(state="normal", text="Carregar Save (.fm)")
        self.lbl_estado.configure(text="Erro ao carregar o save.")
        messagebox.showerror("Erro", f"Não foi possível abrir o save:\n{mensagem}")


if __name__ == "__main__":
    app = App()
    app.mainloop()
