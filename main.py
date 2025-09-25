import os
import glob
import json
import base64
import logging
import requests
import traceback
import pyautogui
import pyperclip
from time import sleep
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from anticaptchaofficial.imagecaptcha import imagecaptcha
import fitz
import re
import tempfile
import shutil
import unicodedata

API_DADOS_URL = "SUA_API_AQUI"
API_ENVIO_URL = "SUA_API_AQUI"
ANTI_CAPTCHA_KEY = "SUA_CHAVE_AQUI"
URL_TJMG = "SEU_LINK_AQUI"

DOWNLOAD_DIR = os.path.abspath("downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

def configurar_navegador():
    opcoes = ChromeOptions()
    opcoes.add_experimental_option("prefs", {
    "download.default_directory": DOWNLOAD_DIR,
    "safebrowsing.enabled": True,              
    "download.panel.shown": False     
})
    opcoes.add_argument("--start-maximized")
    opcoes.add_argument("--disable-popup-blocking")
    opcoes.add_argument("--disable-gpu")
    opcoes.add_argument("--no-sandbox")
    return webdriver.Chrome(
        options=opcoes)

def carregar_dados_api():
    try:
        resposta = requests.get(API_DADOS_URL)
        resposta.raise_for_status()
        logging.info("✅ Dados carregados com sucesso da API.")
        return resposta.json()
    except requests.exceptions.RequestException as erro:
        logging.error(f"❌ Erro ao buscar dados na API: {erro}")
        exit()

def enviar_erro_para_api(id_processo, mensagem):
    payload = {"id": id_processo, "resultado": mensagem}
    try:
        resposta = requests.post(API_ENVIO_URL, data=payload)
        logging.info(f"🚫 Erro enviado para API: {mensagem} | ID: {id_processo} | Resposta: {resposta.text}")
    except Exception as erro:
        logging.error(f"Erro ao enviar erro para API: {erro}")

def enviar_pdf_para_api(id_processo, base64_pdf, linha_digitavel):
    payload = {
        "id": id_processo,
        "resultado": "GUIA GERADA",
        "guia_base64": base64_pdf,
        "linha_digitavel": linha_digitavel
    }
    try:
        resposta = requests.post(API_ENVIO_URL, data=payload)
        logging.info(f"✅ PDF enviado com sucesso. ID: {id_processo} | Resposta: {resposta.text}")
    except Exception as erro:
        logging.error(f"Erro ao enviar PDF para API: {erro}")

def extrair_linha_digitavel_do_pdf(base64_pdf):
    try:
        pdf_bytes = base64.b64decode(base64_pdf)
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            texto = "".join(p.get_text() for p in doc)
        match = re.search(r"(\d{5}\.\d{5}\s\d{5}\.\d{6}\s\d{5}\.\d{6}\s\d\s\d{14})", texto)
        return match.group(1) if match else None
    except Exception as e:
        logging.error(f"❌ Erro ao extrair linha digitável do PDF: {e}")
        return None
    
def adicionar_observacoes_ao_pdf(caminho_pdf, observacoes):
    try:
        with fitz.open(caminho_pdf) as doc:
            pagina = doc[0]

            # Força quebras de linha nos pontos desejados
            texto = observacoes.replace("AUTOR:", "\nAUTOR:").replace("REU:", "\nREU:").strip()

            x = 420
            y = 740
            largura = 260
            altura = 60

            retangulo = fitz.Rect(x, y, x + largura, y + altura)

            # Fundo branco para apagar o que tiver atrás
            pagina.draw_rect(retangulo, color=(1, 1, 1), fill=(1, 1, 1))

            # Inserção do texto no retângulo
            pagina.insert_textbox(
                retangulo,
                texto,
                fontname="helv",
                fontsize=9,
                color=(0, 0, 0),
                align=0  # alinhado à esquerda
            )

            # Salva em arquivo temporário
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            tmp.close()
            doc.save(tmp.name)
            caminho_temp = tmp.name

        shutil.move(caminho_temp, caminho_pdf)
        logging.info("✍️ Observações inseridas no PDF com sucesso.")
    except Exception as e:
        logging.error(f"❌ Erro ao inserir observações no PDF: {e}")

def selecionar_tipo(driver, wait, num_processo, tipo_texto, clicar_aba_se_falhar=False):
    try:
        select_tipo = Select(wait.until(EC.element_to_be_clickable((By.ID, "emissaoDeGuia1:tipoProcesso"))))
        select_tipo.select_by_visible_text(tipo_texto)
        sleep(1)
        campo_processo = wait.until(EC.presence_of_element_located((By.ID, "emissaoDeGuiaProcessoEletronico:numeroProcesso")))
        campo_processo.clear()
        campo_processo.send_keys(num_processo)
        driver.find_element(By.ID, "emissaoDeGuiaProcessoEletronico:buscarProcesso").click()
        sleep(2)
        try:
            botao_fechar = wait.until(EC.presence_of_element_located((By.ID, "frmButtoFechar:j_id15")))
            logging.warning(f"❌ Processo {num_processo} não encontrado para tipo '{tipo_texto}'.")
            botao_fechar.click()
            if clicar_aba_se_falhar:
                aba = wait.until(EC.element_to_be_clickable((By.ID, "formTabAreas:j_id29")))
                aba.click()
                sleep(2)
            return False
        except:
            logging.info(f"✅ Processo encontrado: {tipo_texto}")
            return True
    except Exception as erro:
        logging.warning(f"⚠️ Erro ao selecionar tipo '{tipo_texto}': {erro}")
        return False

def normalizar_texto(texto):
    return unicodedata.normalize('NFKD', texto).encode('ASCII', 'ignore').decode('ASCII').lower().strip()

def preencher_dados_emitente(driver, item, wait, id_processo):
    try:
        Select(wait.until(EC.element_to_be_clickable((By.ID, "emissaoDeGuiaProcessoEletronico:idTipoGuia")))).select_by_visible_text("Atos ocasionais / outras despesas")
        sleep(2)
        wait.until(EC.presence_of_element_located((By.ID, "atosOcasionaisForm:j_id70:5:idQtdAto"))).send_keys("1")
        driver.find_element(By.ID, "atosOcasionaisForm:nomeRazaoSocial").send_keys(item.get("nome_pagador"))
        driver.find_element(By.ID, "atosOcasionaisForm:cpfcnpj").send_keys(item.get("cnpj_pagador"))
        
        # Adiciona validação ao valor da UF
        uf_input = item.get("uf", "").strip().upper()
        select_uf = Select(driver.find_element(By.ID, "atosOcasionaisForm:ufSiglaEmitente"))

        # Procura o valor entre as options
        uf_encontrado = False
        for option in select_uf.options:
            if option.get_attribute("value").strip().upper() == uf_input:
                select_uf.select_by_value(option.get_attribute("value"))
                uf_encontrado = True
                break

        if not uf_encontrado:
            raise Exception(f"UF '{uf_input}' não encontrada na lista de opções.")
        sleep(1)

        municipio_input = normalizar_texto(item.get("municipio"))
        select_municipio = Select(driver.find_element(By.ID, "atosOcasionaisForm:codigoMunicipioEmitente"))

        encontrado = False
        for option in select_municipio.options:
            texto_option = normalizar_texto(option.text)
            if texto_option == municipio_input:
                select_municipio.select_by_visible_text(option.text)
                encontrado = True
                break

        if not encontrado:
            raise Exception(f"Município '{item.get('municipio')}' não encontrado na lista.")

        sleep(1)
        driver.find_element(By.ID, "atosOcasionaisForm:enderecoEmitente").send_keys(item.get("endereco"))
        driver.find_element(By.ID, "atosOcasionaisForm:bairroEmitente").send_keys(item.get("bairro"))
        driver.find_element(By.ID, "atosOcasionaisForm:cepEmitente").send_keys(item.get("cep"))
        return True
    except Exception as erro:
        logging.warning(f"❌ Erro ao preencher dados do emitente: {erro}")
        enviar_erro_para_api(id_processo, "Município não encontrado ou inválido")
        return False

def verificar_erros(driver):
    erros_xpath = [
        "//span[contains(text(), 'CPF/CNPJ inválido')]",
        "//span[contains(text(), 'CPF inválido')]",
        "//span[contains(text(), 'CNPJ inválido')]",
        "//span[contains(text(), 'Campo obrigatório')]"
    ]
    for xpath in erros_xpath:
        try:
            elemento = driver.find_element(By.XPATH, xpath)
            if elemento.is_displayed():
                logging.warning(f"❌ Erro detectado na página: {elemento.text}")
                return True
        except:
            continue
    return False

def resolver_captcha(caminho_img):
    solver = imagecaptcha()
    solver.set_verbose(1)
    solver.set_key(ANTI_CAPTCHA_KEY)
    return solver.solve_and_return_solution(caminho_img) or None

def resolver_e_confirmar_captcha(driver, wait, id_processo, max_tentativas=3):
    for tentativa in range(1, max_tentativas + 1):
        try:
            captcha_element = wait.until(EC.visibility_of_element_located(
                (By.ID, "atosOcasionaisForm:imgCaptcha")
            ))
            
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", captcha_element)
            sleep(1)  

            captcha_base64 = driver.execute_async_script("""
                const img = arguments[0], callback = arguments[1];
                const canvas = document.createElement('canvas');
                canvas.width = img.width;
                canvas.height = img.height;
                const ctx = canvas.getContext('2d');
                const image = new Image();
                image.crossOrigin = 'Anonymous';
                image.onload = function() {
                    ctx.drawImage(image, 0, 0);
                    callback(canvas.toDataURL('image/png').split(',')[1]);
                };
                image.onerror = function() {
                    callback(null);
                };
                image.src = img.src;
            """, captcha_element)

            if not captcha_base64:
                raise Exception("Falha ao capturar captcha")

            with open("captcha.jpeg", "wb") as f:
                f.write(base64.b64decode(captcha_base64))

            resposta_captcha = resolver_captcha("captcha.jpeg")
            if not resposta_captcha:
                raise Exception("Captcha não resolvido")

            campo_captcha = driver.find_element(By.ID, "atosOcasionaisForm:verifyCaptcha")
            campo_captcha.clear()
            campo_captcha.send_keys(resposta_captcha.strip())

            driver.find_element(By.ID, "atosOcasionaisForm:botaoConfirmarGeracaoDeGuia").click()
            sleep(5)

            erro_captcha = driver.find_elements(By.XPATH, "//span[contains(text(), 'Código de verificação inválido')]")
            if erro_captcha:
                raise Exception("Código de verificação inválido")

            try:
                form_fechar = driver.find_element(By.ID, "frmButtoFechar")
                if form_fechar.is_displayed():
                    logging.warning("⚠️ Captcha inválido - formulário de fechar exibido. Reiniciando processo...")
                    try:
                        botao_fechar = driver.find_element(By.ID, "frmButtoFechar:j_id15")
                        botao_fechar.click()
                        sleep(2)
                    except:
                        logging.warning("⚠️ Não foi possível clicar no botão de fechar, página será recarregada.")
                    return False
            except NoSuchElementException:
                pass

            logging.info(f"✅ Captcha resolvido na tentativa {tentativa}/{max_tentativas}")
            return True

        except Exception as erro:
            logging.warning(f"❌ Tentativa {tentativa}/{max_tentativas} falhou: {erro}")

            if tentativa == max_tentativas:
                return False

            sleep(2)  
    return False

def executar_automacao():
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 1

    dados_lote = carregar_dados_api()
    if not dados_lote:
        logging.warning("⚠️ Nenhum dado retornado da API.")
        sleep(3)
        return

    driver = None
    try:
        driver = configurar_navegador()
        wait = WebDriverWait(driver, 15)

        for item in dados_lote:
            id_processo = str(item.get("id")).strip()
            num_processo = str(item.get("num_processo")).strip()
            processo_concluido = False

            while not processo_concluido:
                try:
                    driver.get(URL_TJMG)
                    sleep(2)

                    if not selecionar_tipo(driver, wait, num_processo, "Eletrônico (eproc 1º grau)", clicar_aba_se_falhar=True):
                        if not selecionar_tipo(driver, wait, num_processo, "Eletrônico (PJe)"):
                            enviar_erro_para_api(id_processo, "Processo não encontrado")
                            break

                    if not preencher_dados_emitente(driver, item, wait, id_processo):
                        break

                    if verificar_erros(driver):
                        enviar_erro_para_api(id_processo, "Dados inválidos")
                        break

                    if not resolver_e_confirmar_captcha(driver, wait, id_processo):
                        logging.info(f"🔁 Captcha falhou no processo {id_processo}, reiniciando...")
                        driver.refresh()
                        sleep(3)
                        continue

                    arquivo_pdf = None

                    while True: # Loop infinito
                        try:
                            logging.info("Nova tentativa de download do PDF...")
                            driver.maximize_window()
                            sleep(1) # Espera a janela maximizar

                            # --- LINHAS ADICIONADAS PARA GARANTIR O FOCO ---
                            logging.info("Trazendo a janela do navegador para o foco...")
                            # Clica em um ponto seguro no topo da tela (ex: barra de abas/endereço)
                            pyautogui.click(x=300, y=50) 
                            sleep(1) # Pequena pausa para garantir que a janela está ativa
                            # ----------------------------------------------

                            botao_pos = pyautogui.locateOnScreen('botao_download.png', confidence=0.7)
                            if not botao_pos:
                                raise Exception("Botão de download (imagem) não encontrado na tela.")

                            pyautogui.click(pyautogui.center(botao_pos))
                            logging.info("🖱️ Botão de download clicado com sucesso.")
                            sleep(2)

                            # Define o caminho do arquivo e remove se já existir de uma tentativa anterior
                            caminho_completo = os.path.join(DOWNLOAD_DIR, f"{id_processo}_guia.pdf")
                            if os.path.exists(caminho_completo):
                                os.remove(caminho_completo)

                            pyperclip.copy(caminho_completo)
                            pyautogui.hotkey("ctrl", "v")
                            sleep(1)
                            pyautogui.press("enter")
                            logging.info(f"📥 Caminho digitado: {caminho_completo}")
                            
                            sleep(1)
                            pyautogui.press('esc')
                            logging.info("🖱️ Tecla 'ESC' pressionada para fechar a notificação de download.")

                            # Espera o download terminar (.crdownload sumir)
                            timeout, elapsed = 45, 0
                            while any(f.endswith('.crdownload') for f in os.listdir(DOWNLOAD_DIR)):
                                sleep(1)
                                elapsed += 1
                                if elapsed >= timeout:
                                    raise Exception("Download não finalizou (arquivo .crdownload persistiu).")

                            sleep(2) # Pausa para o sistema de arquivos finalizar a escrita

                            # Verifica se o PDF final realmente existe
                            if os.path.exists(caminho_completo):
                                arquivo_pdf = caminho_completo
                                logging.info(f"✅ SUCESSO! PDF baixado: {arquivo_pdf}")
                                break  # Sai do loop infinito de download
                            else:
                                raise Exception("PDF não foi encontrado após o download supostamente ter terminado.")

                        except Exception as e:
                            logging.warning(f"⚠️ Falha na tentativa de download: {e}")
                            logging.info("O robô aguardará 5 segundos antes de tentar novamente.")
                            sleep(5) # Pausa antes de recomeçar o loop

                    if not arquivo_pdf:
                        logging.error("Erro crítico: saiu do loop de download sem um arquivo PDF válido.")
                        raise Exception("Falha crítica no download que não deveria ocorrer.")
                    
                    observacoes = item.get("observacoes", "").strip()
                    if observacoes:
                        adicionar_observacoes_ao_pdf(arquivo_pdf, observacoes)

                    with open(arquivo_pdf, "rb") as f:
                        conteudo_pdf = f.read()
                        base64_pdf = base64.b64encode(conteudo_pdf).decode("utf-8")
                    os.remove(arquivo_pdf)
                    logging.info(f"📄 PDF lido e removido: {arquivo_pdf}")

                    linha_digitavel = extrair_linha_digitavel_do_pdf(base64_pdf)
                    if not linha_digitavel:
                        enviar_erro_para_api(id_processo, "Linha digitável não encontrada no PDF")
                        break

                    enviar_pdf_para_api(id_processo, base64_pdf, linha_digitavel)

                    processo_concluido = True  # ✅ Finalizou o processo com sucesso

                except Exception as erro:
                    logging.error(f"❌ Erro inesperado no processo ID {id_processo}: {erro}")
                    traceback.print_exc()
                    break  

    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    executar_automacao()