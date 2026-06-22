import os
import sys
import pandas as pd
# pyrefly: ignore [missing-import]
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Adiciona o diretório raiz do projeto ao PATH para importação correta do config.py
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class GoogleSheetsLoader:
    """
    Camada L (Load) do pipeline ETL.
    Autentica com a API do Google Sheets e escreve/acrescenta os dados tratados.
    """
    def __init__(self):
        self.credentials_file = config.GOOGLE_CREDENTIALS_FILE
        self.spreadsheet_id = config.SPREADSHEET_ID
        self.sheet_name = config.SHEET_NAME
        self.write_mode = config.WRITE_MODE.lower()
        self.service = None

    def _validate_config(self):
        """Valida se as configurações necessárias estão corretas antes de prosseguir."""
        # 1. Verifica se o ID da planilha é o valor padrão/placeholder
        if not self.spreadsheet_id or self.spreadsheet_id == "1_your_spreadsheet_id_here":
            raise ValueError(
                "Configuração Invalida: O SPREADSHEET_ID em config.py não foi preenchido. "
                "Por favor, configure com o ID real da sua planilha do Google Sheets."
            )

        # 2. Verifica se o arquivo de credenciais existe
        if not os.path.exists(self.credentials_file):
            raise FileNotFoundError(
                f"Credenciais não encontradas: O arquivo '{self.credentials_file}' não existe no diretório raiz.\n"
                "Para prosseguir, siga as instruções no implementation_plan.md para criar sua "
                "Conta de Serviço no Google Cloud, baixar o arquivo JSON de chaves e salvá-lo "
                "como 'credentials.json' na raiz deste projeto."
            )

    def authenticate(self):
        """Autentica na API do Google Sheets usando a Conta de Serviço."""
        self._validate_config()
        
        scopes = ['https://www.googleapis.com/auth/spreadsheets']
        print(f"Autenticando via Conta de Serviço com o arquivo: {self.credentials_file}")
        
        try:
            creds = service_account.Credentials.from_service_account_file(
                self.credentials_file,
                scopes=scopes
            )
            self.service = build('sheets', 'v4', credentials=creds)
            print("Autenticação com o Google Sheets API realizada com sucesso!")
        except Exception as e:
            raise RuntimeError(f"Falha ao inicializar o cliente do Google Sheets: {e}")

    def _ensure_sheet_exists(self, sheet_client):
        """Verifica se a aba (sheet tab) existe na planilha e a cria se não existir."""
        try:
            spreadsheet = sheet_client.get(spreadsheetId=self.spreadsheet_id).execute()
            sheets = spreadsheet.get('sheets', [])
            sheet_titles = [s.get('properties', {}).get('title') for s in sheets]

            if self.sheet_name not in sheet_titles:
                print(f"Aba '{self.sheet_name}' não encontrada na planilha. Criando nova aba...")
                batch_update_request_body = {
                    'requests': [
                        {
                            'addSheet': {
                                'properties': {
                                    'title': self.sheet_name
                                }
                            }
                        }
                    ]
                }
                sheet_client.batchUpdate(
                    spreadsheetId=self.spreadsheet_id,
                    body=batch_update_request_body
                ).execute()
                print(f"Aba '{self.sheet_name}' criada com sucesso!")
        except Exception as e:
            raise RuntimeError(f"Erro ao verificar/criar a aba: {e}")

    def load(self, df: pd.DataFrame):
        """
        Carrega o DataFrame Pandas na planilha do Google Sheets com base no modo configurado.
        """
        if df.empty:
            print("Aviso: O DataFrame de entrada está vazio. Nenhuma ação de carga realizada.")
            return

        if not self.service:
            self.authenticate()

        # Substitui NaN/NaT por string vazia para evitar problemas de exibição no Sheets
        df_sheets = df.fillna('')

        # Converte valores booleanos para strings amigáveis
        if 'stock' in df_sheets.columns:
            df_sheets['stock'] = df_sheets['stock'].map({True: 'Disponível', False: 'Indisponível'})

        sheet_client = self.service.spreadsheets()

        # Garante que a aba existe na planilha antes de gravar
        self._ensure_sheet_exists(sheet_client)

        if self.write_mode == 'overwrite':
            self._load_overwrite(sheet_client, df_sheets)
        elif self.write_mode == 'append':
            self._load_append(sheet_client, df_sheets)
        else:
            raise ValueError(f"Modo de escrita desconhecido: '{self.write_mode}'. Escolha 'overwrite' ou 'append'.")

    def _load_overwrite(self, sheet_client, df: pd.DataFrame):
        """Limpa a aba atual e insere os dados (com cabeçalho)."""
        print(f"Iniciando gravação no modo 'overwrite' na aba '{self.sheet_name}'...")
        
        # 1. Limpa a aba inteira
        try:
            sheet_client.values().clear(
                spreadsheetId=self.spreadsheet_id,
                range=self.sheet_name
            ).execute()
            print(f"  -> Aba '{self.sheet_name}' limpa com sucesso.")
        except Exception as e:
            print(f"  -> Aviso ao tentar limpar a aba: {e}. Prosseguindo para a gravação.")

        # 2. Prepara os dados (incluindo cabeçalhos)
        values = [df.columns.tolist()] + df.values.tolist()
        body = {'values': values}

        # 3. Grava a partir de A1
        target_range = f"{self.sheet_name}!A1"
        try:
            result = sheet_client.values().update(
                spreadsheetId=self.spreadsheet_id,
                range=target_range,
                valueInputOption='USER_ENTERED',
                body=body
            ).execute()
            print(f"Sucesso! Gravados {result.get('updatedRows')} linhas (incluindo cabeçalho) no Sheets.")
        except Exception as e:
            raise RuntimeError(f"Erro ao atualizar células na planilha: {e}")

    def _load_append(self, sheet_client, df: pd.DataFrame):
        """Adiciona os dados no final. Se a planilha estiver vazia, grava também o cabeçalho."""
        print(f"Iniciando gravação no modo 'append' na aba '{self.sheet_name}'...")

        # 1. Verifica se a planilha já tem dados verificando a célula A1
        try:
            result = sheet_client.values().get(
                spreadsheetId=self.spreadsheet_id,
                range=f"{self.sheet_name}!A1"
            ).execute()
            has_data = len(result.get('values', [])) > 0
        except Exception:
            # Caso a aba seja nova ou dê erro de leitura, assume vazia
            has_data = False

        # 2. Se estiver vazia, grava cabeçalhos + dados. Se já tiver dados, grava apenas os valores
        if not has_data:
            print("  -> A planilha parece estar vazia. Gravando cabeçalho junto com os dados.")
            values = [df.columns.tolist()] + df.values.tolist()
        else:
            print("  -> Planilha já possui dados. Anexando apenas os novos registros.")
            values = df.values.tolist()

        body = {'values': values}
        target_range = f"{self.sheet_name}!A1"

        try:
            result = sheet_client.values().append(
                spreadsheetId=self.spreadsheet_id,
                range=target_range,
                valueInputOption='USER_ENTERED',
                insertDataOption='INSERT_ROWS',
                body=body
            ).execute()
            updated_range = result.get('updates', {}).get('updatedRange', 'N/A')
            updated_rows = result.get('updates', {}).get('updatedRows', 0)
            print(f"Sucesso! Anexados {updated_rows} linhas no intervalo {updated_range} no Sheets.")
        except Exception as e:
            raise RuntimeError(f"Erro ao anexar linhas na planilha: {e}")

if __name__ == "__main__":
    # Teste autônomo de inicialização do Loader
    print("Iniciando teste do GoogleSheetsLoader...")
    loader = GoogleSheetsLoader()
    try:
        # Tenta validar a configuração. Esperamos que falhe caso o usuário
        # ainda não tenha adicionado o credentials.json ou o SPREADSHEET_ID.
        loader._validate_config()
        print("Configurações validadas com sucesso!")
    except Exception as e:
        print(f"\n[Validação de Teste Esperada]\n{e}")
