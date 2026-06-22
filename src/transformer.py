import pandas as pd
import re
from datetime import datetime

class ECommerceTransformer:
    """
    Camada T (Transform) do pipeline ETL.
    Utiliza o Pandas para realizar limpeza, padronização e validação dos dados de e-commerce.
    """
    def __init__(self):
        # Mapeamento de avaliações textuais em inglês para inteiros correspondentes
        self.rating_map = {
            'one': 1,
            'two': 2,
            'three': 3,
            'four': 4,
            'five': 5
        }

    def transform(self, raw_data: list[dict]) -> pd.DataFrame:
        """
        Executa o pipeline completo de limpeza e transformação dos dados.
        Retorna um Pandas DataFrame limpo e estruturado.
        """
        # 1. Carrega os dados brutos no DataFrame
        if not raw_data:
            print("Aviso: Dados de entrada vazios para transformação.")
            return pd.DataFrame(columns=['title', 'price', 'rating', 'stock', 'link', 'image', 'date_extracted'])

        df = pd.DataFrame(raw_data)

        # Garante a existência de todas as colunas esperadas
        expected_cols = ['title', 'price', 'rating', 'stock', 'link', 'image']
        for col in expected_cols:
            if col not in df.columns:
                df[col] = None

        # 2. Descarte de registros sem título (Regra de Negócio)
        # Remove nulos e linhas onde o título é puramente espaços
        df = df.dropna(subset=['title'])
        df = df[df['title'].astype(str).str.strip() != '']

        # 3. Limpeza de espaços em branco (strip) em todas as colunas de texto
        string_cols = ['title', 'link', 'image']
        for col in string_cols:
            df[col] = df[col].astype(str).str.strip()

        # 4. Normalização do Preço (remover símbolos de moeda, tratar nulos como 0.0)
        # Extrai o padrão decimal de números e ponto (ex: '£51.77' -> '51.77')
        df['price'] = df['price'].astype(str).str.extract(r'([\d.]+)')[0]
        # Converte para numérico e preenche possíveis erros ou ausências com 0.0
        df['price'] = pd.to_numeric(df['price'], errors='coerce').fillna(0.0)

        # 5. Mapeamento do Rating (converter de texto em inglês para inteiro)
        df['rating'] = (
            df['rating']
            .astype(str)
            .str.strip()
            .str.lower()
            .map(self.rating_map)
            .fillna(0)  # Caso não mapeie, define como 0
            .astype(int)
        )

        # 6. Normalização do Estoque (converter para booleano com base em "in stock")
        df['stock'] = (
            df['stock']
            .astype(str)
            .str.strip()
            .str.lower()
            .str.contains('in stock', na=False)
        )

        # 7. Deduplicação de registros utilizando a coluna 'link'
        initial_count = len(df)
        df = df.drop_duplicates(subset=['link'], keep='first')
        dedup_count = initial_count - len(df)
        if dedup_count > 0:
            print(f"Deduplicação: Removidos {dedup_count} registros duplicados baseados no link.")

        # 8. Adiciona timestamp de processamento
        df['date_extracted'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Ordena as colunas finalizadas
        final_cols = ['title', 'price', 'rating', 'stock', 'link', 'image', 'date_extracted']
        df = df[final_cols]

        return df

if __name__ == "__main__":
    import json
    
    # Massa de dados de teste (contemplando casos extremos, nulos, nicks, etc.)
    mock_raw_data = [
        {
            "title": "A Light in the Attic",
            "price": "£51.77",
            "rating": "Three",
            "stock": "In stock",
            "link": "http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
            "image": "http://books.toscrape.com/media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg"
        },
        {
            "title": "Tipping the Velvet",
            "price": "£53.74",
            "rating": "One",
            "stock": "In stock",
            "link": "http://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html",
            "image": "http://books.toscrape.com/media/cache/26/0c/260c6ae16bce31c8f8c95daddd9f4a1c.jpg"
        },
        {
            "title": "   Book With Leading Spaces  ",
            "price": "£10.99",
            "rating": "Five",
            "stock": "In stock",
            "link": "http://books.toscrape.com/catalogue/spaces-book/index.html",
            "image": "http://books.toscrape.com/media/cache/spaces.jpg"
        },
        {
            "title": "Duplicate Book",
            "price": "£25.00",
            "rating": "Four",
            "stock": "In stock",
            "link": "http://books.toscrape.com/catalogue/duplicate-book/index.html",
            "image": "http://books.toscrape.com/media/cache/duplicate.jpg"
        },
        {
            "title": "Duplicate Book First Edition",
            "price": "£26.00",
            "rating": "Four",
            "stock": "In stock",
            "link": "http://books.toscrape.com/catalogue/duplicate-book/index.html", # Mesmo Link!
            "image": "http://books.toscrape.com/media/cache/duplicate.jpg"
        },
        {
            "title": "Book Out of Stock",
            "price": "£15.00",
            "rating": "Two",
            "stock": "Out of stock",
            "link": "http://books.toscrape.com/catalogue/out-of-stock-book/index.html",
            "image": "http://books.toscrape.com/media/cache/out-of-stock.jpg"
        },
        {
            "title": "Missing Price Book",
            "price": "", # Deve virar 0.0
            "rating": "Three",
            "stock": "In stock",
            "link": "http://books.toscrape.com/catalogue/missing-price/index.html",
            "image": "http://books.toscrape.com/media/cache/missing.jpg"
        },
        {
            "title": "", # Deve ser descartado
            "price": "£9.99",
            "rating": "One",
            "stock": "In stock",
            "link": "http://books.toscrape.com/catalogue/missing-title/index.html",
            "image": "http://books.toscrape.com/media/cache/missing.jpg"
        }
    ]

    print("Iniciando teste do ECommerceTransformer com dados mockados...\n")
    transformer = ECommerceTransformer()
    df_cleaned = transformer.transform(mock_raw_data)

    print("DataFrame resultante:")
    print(df_cleaned.to_string())
    print("\nTipos de dados das colunas:")
    print(df_cleaned.dtypes)
    print("\nInformações gerais:")
    print(f"Total registros originais enviados: {len(mock_raw_data)}")
    print(f"Total registros após limpeza: {len(df_cleaned)}")
