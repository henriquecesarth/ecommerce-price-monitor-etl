import os

# CONFIGURAÇÕES GERAIS
BASE_URL = "http://books.toscrape.com/"

# CONFIGURAÇÕES DO GOOGLE SHEETS
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID", "put_your_spreadsheet_id_here")  # Substitua pelo ID real da sua planilha
SHEET_NAME = os.getenv("SHEET_NAME", "Produtos")
WRITE_MODE = os.getenv("WRITE_MODE", "overwrite")  # 'overwrite' ou 'append'


# CONFIGURAÇÕES DO BROWSER
HEADLESS = True
BROWSER_TIMEOUT = 30000  # 30 segundos em milissegundos
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# SELETORES CSS (Books to Scrape)
SELECTOR_PRODUCT_CARD = "article.product_pod"
SELECTOR_PRODUCT_TITLE = "h3 a"          # Usar o atributo 'title' para pegar o título completo
SELECTOR_PRODUCT_PRICE = "p.price_color"  # Ex: £51.77
SELECTOR_PRODUCT_RATING = "p.star-rating" # Pegar classe (ex: 'star-rating Three')
SELECTOR_PRODUCT_STOCK = "p.instock.availability" # Ex: 'In stock'
SELECTOR_PRODUCT_LINK = "h3 a"            # Atributo 'href'
SELECTOR_PRODUCT_IMAGE = "div.image_container img" # Atributo 'src'

SELECTOR_NEXT_PAGE = "li.next a"          # Botão 'Next' para paginação
