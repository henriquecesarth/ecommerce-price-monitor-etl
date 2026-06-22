import os
import sys
# Adiciona o diretório raiz do projeto ao PATH para importação correta dos pacotes do src
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
import time
from src.extractor import AsyncECommerceExtractor

from src.transformer import ECommerceTransformer
from src.loader import GoogleSheetsLoader
import config

async def run_etl():
    """Orquestrador principal do pipeline ETL."""
    start_time = time.time()
    print("=" * 60)
    print("   INICIANDO PIPELINE ETL - MONITOR DE PREÇOS E-COMMERCE")
    print("=" * 60)

    # 1. ETAPA DE EXTRAÇÃO (Extract)
    print("\n--- [ETAPA 1/3] Extração (Playwright) ---")
    extractor = AsyncECommerceExtractor()
    raw_data = []
    
    try:
        print("Inicializando o navegador assíncrono...")
        await extractor.start()
        
        # Limitamos a 3 páginas por padrão para evitar raspagens muito longas em testes.
        # Ajuste no arquivo de configuração se quiser raspar o site inteiro.
        max_pages = getattr(config, 'MAX_PAGES_LIMIT', 3)
        print(f"Iniciando raspagem a partir de: {config.BASE_URL} (Limite: {max_pages} páginas)")
        raw_data = await extractor.run_scraper(config.BASE_URL, max_pages=max_pages)
        
    except Exception as e:
        print(f"[-] Erro crítico na etapa de Extração: {e}")
        return
    finally:
        print("Encerrando sessões de navegação...")
        await extractor.close()

    print(f"[+] Extração finalizada. Total de produtos brutos coletados: {len(raw_data)}")
    if not raw_data:
        print("[-] Nenhum produto coletado. Encerrando pipeline.")
        return

    # 2. ETAPA DE TRATAMENTO (Transform)
    print("\n--- [ETAPA 2/3] Tratamento de Dados (Pandas) ---")
    try:
        transformer = ECommerceTransformer()
        df_cleaned = transformer.transform(raw_data)
        print(f"[+] Tratamento finalizado. Linhas resultantes para envio: {len(df_cleaned)}")
        if df_cleaned.empty:
            print("[-] DataFrame tratado está vazio. Encerrando pipeline.")
            return
        
        # Mostra uma prévia da tabela no console
        print("\nPrévia dos dados tratados:")
        print(df_cleaned.head(3).to_string())
        
    except Exception as e:
        print(f"[-] Erro crítico na etapa de Tratamento: {e}")
        return

    # 3. ETAPA DE CARGA (Load)
    print("\n--- [ETAPA 3/3] Carga de Dados (Google Sheets) ---")
    try:
        loader = GoogleSheetsLoader()
        loader.load(df_cleaned)
    except FileNotFoundError as fnf:
        print(f"\n[-] Erro de configuração: {fnf}")
        print("\n[Aviso] O pipeline foi executado localmente, mas não pôde gravar no Google Sheets.")
        print("[Dica] Para ativar a gravação na nuvem, coloque o seu arquivo JSON de credenciais como 'credentials.json' na raiz.")
    except ValueError as ve:
        print(f"\n[-] Erro de configuração: {ve}")
        print("\n[Aviso] O pipeline foi executado localmente, mas não pôde gravar no Google Sheets.")
        print("[Dica] Configure o ID real da sua planilha do Google Sheets no arquivo 'config.py'.")
    except Exception as e:
        print(f"[-] Erro crítico na etapa de Carga no Google Sheets: {e}")
        print("Por favor, verifique se compartilhou a planilha com o e-mail da conta de serviço e se ela possui permissão de Editor.")
        return

    # FIM DO PROCESSO
    duration = time.time() - start_time
    print("\n" + "=" * 60)
    print(f"   PIPELINE CONCLUÍDO EM {duration:.2f} SEGUNDOS")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(run_etl())
