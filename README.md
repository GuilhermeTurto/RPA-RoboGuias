# 🤖 Automação TJMG – Geração e Envio de Guias em PDF via API

Automação completa para emissão de guias no site do **TJMG (Tribunal de Justiça de Minas Gerais)**, com resolução automática de captcha, download do PDF, extração da linha digitável e envio para uma API central.

---

## 🚀 Funcionalidades Principais

- 🔄 Coleta automática de dados via **API**
- 🧠 Resolução de **captcha com AntiCaptcha API**
- 📝 Preenchimento automatizado de formulários no site do TJMG
- 📥 Download e edição de **PDFs com PyMuPDF (fitz)**
- 💾 Inserção de observações diretamente no PDF
- 🔍 Extração da linha digitável via **regex**
- ☁️ Envio do PDF codificado em **Base64 para uma API**
- ⚠️ Tratamento robusto de erros e logs detalhados

---

## 🧩 Tecnologias Utilizadas

| Categoria | Ferramenta |
|------------|-------------|
| Linguagem | Python 3.x |
| Automação Web | Selenium |
| Interface e Captura | PyAutoGUI, Pyperclip |
| Manipulação de PDF | PyMuPDF (fitz) |
| API Requests | Requests |
| Logging e Debug | Logging, Traceback |
| Captcha Solver | AntiCaptcha API |
| Ambiente Virtual | venv |

---

## ⚙️ Configuração e Execução

### 1️⃣ Clone o repositório
```bash
git clone https://github.com/seu_usuario/nome_do_repositorio.git
cd nome_do_repositorio

## 2️⃣ Crie o ambiente virtual e instale as dependências

python -m venv venv
venv\Scripts\activate     # No Windows
source venv/bin/activate  # No Linux/Mac

pip install -r requirements.txt

3️⃣ Configure suas variáveis no código

Abra o arquivo main.py e substitua os valores:

API_DADOS_URL = "SUA_API_AQUI"
API_ENVIO_URL = "SUA_API_AQUI"
ANTI_CAPTCHA_KEY = "SUA_CHAVE_AQUI"
URL_TJMG = "SEU_LINK_AQUI"

4️⃣ Execute a automação

python main.py

📊 Estrutura do Projeto
📂 automacao-tjmg
 ┣ 📁 __pycache__
 ┣ 📁 venv
 ┣ 📜 main.py
 ┣ 📜 requirements.txt
 ┣ 📜 LICENSE
 ┣ 📜 README.md
 ┣ 📸 botao_download.png
 ┗ 📂 downloads/

📈 Fluxo de Funcionamento

Coleta os dados da API (API_DADOS_URL)

Acessa o site do TJMG e preenche os formulários

Resolve automaticamente o captcha

Faz download do PDF

Adiciona observações (AUTOR/REU)

Extrai a linha digitável

Envia o resultado e o PDF (em base64) para a API de destino

🧠 Logs e Tratamento de Erros

O sistema cria logs detalhados de cada execução:

Erros de conexão com API

Falhas de captcha

Campos inválidos no formulário

Tempo limite de download

Linha digitável não encontrada

Esses logs ajudam na manutenção e auditoria do processo automatizado.

👨‍💻 Autor

Desenvolvido por Guilherme Turto
💼 Especialista em automações com Python e soluções digitais
🌐 https://devturtoportifolio.netlify.app/

📸 Instagram: @devturto

📩 Contato para projetos personalizados de automação

🪪 Licença

Este projeto está sob a licença MIT — consulte o arquivo LICENSE
 para mais detalhes.

⭐ Dica

Se este projeto te ajudou, considere deixar uma estrela 🌟 no repositório — isso me ajuda a continuar criando automações úteis e acessíveis com Python.