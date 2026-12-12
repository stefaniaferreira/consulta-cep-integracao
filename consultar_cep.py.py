#OBJETIVO: Consultar CEP via API pública (ViaCEP) e tratar erros de forma robusta.
#Valida o formato do dado antes de chamar a API.
#Configura requisição HTTP com timeout (para não travar se o serviço demorar).
#Trata erros de entrada inválida, CEP inexistente, falha de rede ou erro HTTP (4xx/5xx).
#Registra tudo em um arquivo de log (integracao.log), que é essencial na rotina de sustentação.
import json
import logging
import re
import urllib.error
import urllib.request

# Configura registro de eventos (logs) para simular acompanhamento em sustentação
logging.basicConfig(
    filename="integracao.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
)

# Função para limpar e validar o CEP
def limpar_e_validar_cep(cep_bruto: str) -> str | None:
    """Remove caracteres não numéricos e verifica se o CEP tem 8 dígitos."""
    cep_limpo = re.sub(r"\D", "", cep_bruto)
    if len(cep_limpo) != 8:
        return None
    return cep_limpo

# Função para consultar a API ViaCEP
def consultar_viacep(cep: str, timeout_segundos: int = 5) -> dict:
    """Faz requisição HTTP GET na API ViaCEP e trata possíveis falhas."""
    url = f"https://viacep.com.br/ws/{cep}/json/"
    headers = {
        "User-Agent": "EstudoIntegracaoAPI-Junior/1.0",
        "Accept": "application/json",
    }

    req = urllib.request.Request(url, headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=timeout_segundos) as resposta:
            status_code = resposta.getcode()
            corpo_bruto = resposta.read().decode("utf-8")
            dados = json.loads(corpo_bruto)

            # A API ViaCEP retorna HTTP 200 com {"erro": "true"} quando o CEP não existe
            if isinstance(dados, dict) and dados.get("erro") in (True, "true"):
                logging.warning(f"CEP {cep} não encontrado na base (HTTP {status_code}).")
                return {"sucesso": False, "motivo": "CEP não encontrado na API."}

            logging.info(f"Consulta bem-sucedida para CEP {cep} (HTTP {status_code}).")
            return {"sucesso": True, "dados": dados}

    except urllib.error.HTTPError as e:
        logging.error(f"Erro HTTP {e.code} ao consultar CEP {cep}: {e.reason}")
        return {"sucesso": False, "motivo": f"Erro HTTP {e.code} retornado pela API."}

    except urllib.error.URLError as e:
        logging.error(f"Falha de conexão/rede ao consultar CEP {cep}: {e.reason}")
        return {"sucesso": False, "motivo": "Falha de rede ou tempo limite esgotado."}

    except json.JSONDecodeError:
        logging.error(f"Resposta inválida (não é JSON válido) ao consultar CEP {cep}.")
        return {"sucesso": False, "motivo": "Resposta da API em formato inválido."}

# Função principal que orquestra a entrada do usuário, valida o CEP e exibe o resultado
def main() -> None:
    entrada = input("Digite o CEP (somente números ou 00000-000): ").strip()
    cep_valido = limpar_e_validar_cep(entrada)

    if not cep_valido:
        mensagem = f"Entrada inválida informada pelo usuário: '{entrada}'"
        logging.warning(mensagem)
        print("CEP inválido. Informe exatamente 8 dígitos numéricos.")
        return

    resultado = consultar_viacep(cep_valido)

    if resultado["sucesso"]:
        endereco = resultado["dados"]
        print("\nEndereço encontrado:")
        print(f"Logradouro : {endereco.get('logradouro') or 'Não informado'}")
        print(f"Bairro     : {endereco.get('bairro') or 'Não informado'}")
        print(f"Cidade/UF  : {endereco.get('localidade')}/{endereco.get('uf')}")
        print(f"CEP        : {endereco.get('cep')}")
    else:
        print(f"\nNão foi possível concluir a consulta: {resultado['motivo']}")
        print("Detalhes técnicos registrados em integracao.log.")

# Ponto de entrada do script
if __name__ == "__main__":
    main()