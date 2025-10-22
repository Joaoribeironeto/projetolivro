import os
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, ttk
import google.generativeai as genai
from PIL import Image
import fitz  # PyMuPDF
from docx import Document # <-- Importação já existente, mas crucial para a nova função
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class GeminiOCRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Modernizador de Textos com IA (Alpha)") # <-- Título atualizado
        self.root.geometry("800x600")

        self.api_key_configured = False
        self.model = None

        self.setup_ui()
        self.setup_gemini()

    def setup_ui(self):
        """Configura a interface gráfica do usuário (GUI)."""
        top_frame = tk.Frame(self.root, pady=10)
        top_frame.pack(fill=tk.X, padx=10)

        self.btn_select = tk.Button(top_frame, text="Selecionar PDF", command=self.select_and_process_file)
        self.btn_select.pack(side=tk.LEFT, padx=(0, 10))
        
        self.btn_save = tk.Button(top_frame, text="Baixar DOCX", command=self.save_as_docx_structured)
        self.btn_save.pack(side=tk.LEFT)

        self.status_label = tk.Label(self.root, text="Aguardando arquivo...", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.progress_bar = ttk.Progressbar(self.root, orient="horizontal", mode="determinate")
        self.progress_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=5)

        text_frame = tk.Frame(self.root)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        tk.Label(text_frame, text="Texto Modernizado e Estruturado:").pack(anchor=tk.W)
        self.text_area = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, font=("Arial", 11))
        self.text_area.pack(fill=tk.BOTH, expand=True)

    def setup_gemini(self):
        """Configura e valida a API Key do Google Gemini."""
        try:
            api_key = os.environ.get("GOOGLE_API_KEY")
            if not api_key:
                raise ValueError("Variável GOOGLE_API_KEY não encontrada no arquivo .env ou no ambiente.")
            
            genai.configure(api_key=api_key)
            
            # <-- ALTERAÇÃO TENTATIVA 2
            # Usando o nome do modelo estável da família 1.0 Pro Vision
            self.model = genai.GenerativeModel('models/gemini-2.5-flash')
            
            self.api_key_configured = True
            self.status_label.config(text="Pronto. API do Gemini configurada com sucesso.")
        except Exception as e:
            messagebox.showerror("Erro de Configuração", f"Falha ao configurar a API do Gemini: {e}\n\nVerifique se o arquivo .env existe e contém a variável GOOGLE_API_KEY.")
            self.btn_select.config(state=tk.DISABLED)
            self.btn_save.config(state=tk.DISABLED)
            self.status_label.config(text="Erro: API Key não configurada.")
    
    # ... (A função select_and_process_file permanece a mesma)
    def select_and_process_file(self):
        if not self.api_key_configured:
            messagebox.showwarning("Aviso", "A API do Gemini não está configurada.")
            return

        filepath = filedialog.askopenfilename(title="Selecione um PDF ou Imagem", filetypes=(('Arquivos Suportados', '*.pdf *.png *.jpg *.jpeg'),))

        if not filepath:
            return

        self.text_area.delete(1.0, tk.END)
        self.progress_bar['value'] = 0
        self.root.update_idletasks()
        
        try:
            extracted_text = self.process_file_with_gemini(filepath)
            self.text_area.insert(tk.END, extracted_text)
            self.status_label.config(text=f"Processamento concluído: {Path(filepath).name}")
            messagebox.showinfo("Sucesso", "O texto foi modernizado com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro de Processamento", f"Ocorreu um erro: {e}")
            self.status_label.config(text="Falha no processamento.")
        finally:
            self.progress_bar['value'] = 0

    def process_file_with_gemini(self, filepath):
        path = Path(filepath)
        file_extension = path.suffix.lower()
        
        self.status_label.config(text=f"Processando {path.name}...")
        self.root.update_idletasks()

        # <-- ALTERADO: Este é o nosso novo prompt detalhado
        prompt = """Você é um especialista em digitalização de documentos históricos. Sua tarefa é analisar a imagem de uma página e transcrever seu conteúdo de forma inteligente, respeitando a ordem de leitura humana, independentemente do layout.

**Processo Obrigatório:**

1.  **Análise de Layout Primeiro:** Antes de transcrever, examine a estrutura completa da página. Identifique todos os elementos: texto principal (seja em uma ou mais colunas), títulos, cabeçalhos, rodapés, imagens e legendas.

2.  **Determinar a Ordem de Leitura:** Com base na análise, estabeleça a sequência de leitura lógica que um ser humano seguiria. Para páginas com múltiplas colunas, o texto de uma coluna deve ser lido por completo (de cima para baixo) antes de passar para a próxima coluna (da esquerda para a direita).

3.  **Transcrição Sequencial:** Siga a ordem de leitura que você determinou para transcrever o texto. Garanta que o texto flua de maneira contínua e correta.

**Regras de Conteúdo:**

* **Ortografia:** Modernize a ortografia para o português atual, mas preserve 100% do vocabulário original do autor.
* **Parágrafos:** Mantenha as quebras de parágrafo originais.
* **Imagens:** Se encontrar uma imagem, descreva-a brevemente entre colchetes (ex: `[IMAGEM: Mulheres trabalhando em um moinho]`).

**Formato da Saída:**

* Retorne apenas o texto puro e transcrito, sem nenhuma formatação especial como Markdown (#), asteriscos ou outros símbolos.
"""


        if file_extension == ".pdf":
            pdf_doc = fitz.open(filepath)
            total_pages = len(pdf_doc)
            all_text = []

            for page_num in range(total_pages):
                self.status_label.config(text=f"Processando página {page_num + 1}/{total_pages}...")
                self.progress_bar['value'] = (page_num + 1) / total_pages * 100
                self.root.update_idletasks()

                page = pdf_doc.load_page(page_num)
                pix = page.get_pixmap(dpi=200)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                
                response = self.model.generate_content([prompt, img])
                all_text.append(response.text)
            
            pdf_doc.close()
            return "\n\n\n".join(all_text) # Adiciona mais espaço entre as páginas

        elif file_extension in ['.png', '.jpg', '.jpeg']:
            self.progress_bar['value'] = 50
            img = Image.open(filepath)
            response = self.model.generate_content([prompt, img])
            self.progress_bar['value'] = 100
            return response.text
        else:
            raise ValueError(f"Formato de arquivo '{file_extension}' não suportado.")

    # <-- NOVA FUNÇÃO: Adicionada para salvar o .docx estruturado
    def save_as_docx_structured(self):
        """Salva o conteúdo da área de texto em um arquivo .docx, respeitando a estrutura de títulos e parágrafos."""
        content = self.text_area.get(1.0, tk.END).strip()
        if not content:
            messagebox.showwarning("Aviso", "Não há texto para salvar.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Documento Word", "*.docx"), ("Todos os arquivos", "*.*")],
            title="Salvar como DOCX Estruturado"
        )

        if not filepath:
            return

        try:
            document = Document()
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('## '):
                    document.add_heading(line.replace('## ', ''), level=2)
                elif line.startswith('# '):
                    document.add_heading(line.replace('# ', ''), level=1)
                elif line:
                    document.add_paragraph(line)

            document.save(filepath)
            messagebox.showinfo("Sucesso", f"Arquivo estruturado salvo com sucesso em:\n{filepath}")
            self.status_label.config(text=f"Arquivo salvo: {Path(filepath).name}")
        except Exception as e:
            messagebox.showerror("Erro ao Salvar", f"Não foi possível salvar o arquivo estruturado:\n{e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = GeminiOCRApp(root)
    root.mainloop()