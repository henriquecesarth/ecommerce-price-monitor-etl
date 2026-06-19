import sys
import os
import asyncio
from urllib.parse import urljoin
from playwright.async_api import async_playwright

# Adiciona o diretório raiz do projeto ao PATH para importação correta do config.py
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class AsyncECommerceExtractor:
    """
    Camada E (Extraction) do pipeline.
    Gerencia a navegação do Playwright, lida com paginação e extrai os dados brutos.
    """
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    async def start(self):
        """Inicializa o navegador Playwright."""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=config.HEADLESS
        )
        self.context = await self.browser.new_context(
            user_agent=config.USER_AGENT
        )
        self.page = await self.context.new_page()
        self.page.set_default_timeout(config.BROWSER_TIMEOUT)

    async def close(self):
        """Encerra a sessão do navegador e limpa os recursos."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def _simulate_scroll(self):
        """
        Simula a rolagem humana na página de forma incremental.
        Essencial para forçar o carregamento de imagens/preços dinâmicos (lazy loading).
        """
        for _ in range(3):
            # Rola uma tela inteira para baixo
            await self.page.evaluate("window.scrollBy(0, window.innerHeight)")
            await asyncio.sleep(0.3)
        # Rola de volta ao topo para garantir consistência visual antes da coleta
        await self.page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(0.2)

    async def extract_page_products(self, url: str) -> list[dict]:
        """
        Navega até a URL e extrai as informações brutas de todos os cartões de produtos.
        """
        await self.page.goto(url)
        await self._simulate_scroll()

        # Localiza todos os cartões de produtos
        cards = await self.page.locator(config.SELECTOR_PRODUCT_CARD).all()
        products_data = []

        for card in cards:
            try:
                # 1. Título do Produto (extrai do atributo 'title' para evitar truncamento)
                title_el = card.locator(config.SELECTOR_PRODUCT_TITLE)
                title = await title_el.get_attribute("title")
                if not title:
                    title = await title_el.inner_text()

                # 2. Preço Bruto (ex: '£51.77')
                price_el = card.locator(config.SELECTOR_PRODUCT_PRICE)
                price_raw = await price_el.inner_text()

                # 3. Classificação por Estrelas (contida nas classes CSS, ex: 'star-rating Three')
                rating_el = card.locator(config.SELECTOR_PRODUCT_RATING)
                rating_class = await rating_el.get_attribute("class")
                # Remove o prefixo fixo 'star-rating' para deixar apenas o número por extenso (Three, Four, etc.)
                rating_text = rating_class.replace("star-rating", "").strip() if rating_class else ""

                # 4. Disponibilidade de Estoque (ex: 'In stock')
                stock_el = card.locator(config.SELECTOR_PRODUCT_STOCK)
                stock_raw = await stock_el.inner_text()

                # 5. URL da página do produto (resolve caminhos relativos)
                link_el = card.locator(config.SELECTOR_PRODUCT_LINK)
                relative_link = await link_el.get_attribute("href")
                product_url = urljoin(url, relative_link) if relative_link else ""

                # 6. URL da imagem do produto
                image_el = card.locator(config.SELECTOR_PRODUCT_IMAGE)
                relative_image = await image_el.get_attribute("src")
                image_url = urljoin(url, relative_image) if relative_image else ""

                products_data.append({
                    "title": title.strip() if title else "",
                    "price": price_raw.strip() if price_raw else "",
                    "rating": rating_text,
                    "stock": stock_raw.strip() if stock_raw else "",
                    "link": product_url,
                    "image": image_url
                })
            except Exception as e:
                # Caso um cartão falhe, logamos o erro mas continuamos a raspagem dos demais
                print(f"Erro ao extrair cartão individual: {e}")
                continue

        return products_data

    async def run_scraper(self, start_url: str, max_pages: int = 50) -> list[dict]:
        """
        Orquestra a navegação multipáginas até atingir o limite max_pages ou esgotar a paginação.
        """
        all_products = []
        current_url = start_url
        page_count = 0

        while current_url and page_count < max_pages:
            page_count += 1
            print(f"Raspando página {page_count}: {current_url}")
            try:
                products = await self.extract_page_products(current_url)
                all_products.extend(products)
                print(f"  -> Coletados {len(products)} produtos.")

                # Verifica se há um botão para a próxima página
                next_btn = self.page.locator(config.SELECTOR_NEXT_PAGE)
                if await next_btn.count() > 0:
                    relative_next = await next_btn.get_attribute("href")
                    current_url = urljoin(current_url, relative_next)
                else:
                    print("  -> Final da paginação alcançado.")
                    current_url = None
            except Exception as e:
                print(f"  -> Erro ao raspar a página {current_url}: {e}")
                break

        return all_products

if __name__ == "__main__":
    import json

    async def main():
        extractor = AsyncECommerceExtractor()
        print("Ligando o motor Playwright...")
        await extractor.start()
        try:
            print(f"Iniciando raspagem de teste em: {config.BASE_URL} (Limite: 3 páginas)")
            results = await extractor.run_scraper(config.BASE_URL, max_pages=3)
            
            print(f"\nRaspagem concluída! Total de registros obtidos: {len(results)}")
            print("\nAmostra dos 3 primeiros produtos coletados:")
            print(json.dumps(results[:3], indent=2, ensure_ascii=False))
        finally:
            print("Fechando navegador...")
            await extractor.close()

    asyncio.run(main())
