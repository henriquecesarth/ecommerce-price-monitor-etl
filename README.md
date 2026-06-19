# ecommerce-price-monitor-etl

Um pipeline modular e assíncrono de **ETL (Extract, Transform, Load)** projetado para monitoramento diário de preços de e-commerce. Este projeto simula um cenário real onde uma empresa monitora os preços de seus concorrentes de forma automatizada para ajustar sua própria estratégia comercial.

---

## 💼 O Cenário de Negócio
Imagine um cliente varejista que necessita monitorar os preços dos produtos de seus concorrentes diariamente. Coletar esses dados manualmente é inviável devido ao volume e à frequência das atualizações. 

Esta solução automatiza esse fluxo:
1. **Extrai** os dados diretamente do site concorrente simulando navegação humana para evitar bloqueios.
2. **Trata e limpa** os dados extraídos (normalização de valores monetários, remoção de lixo HTML e conversão de tipos de dados).
3. **Carrega** os resultados estruturados diretamente em uma planilha na nuvem (Google Sheets) para consumo imediato pela equipe de precificação do cliente.

---

## 🏗️ Arquitetura do Sistema

O projeto é dividido em 3 camadas modulares:

```
[Target E-commerce] ➔ [1. Camada de Extração (Playwright Assíncrono)]
                              │
                              ▼
                      [2. Camada de Tratamento (Pandas / Data Cleaning)]
                              │
                              ▼
                      [3. Camada de Carga (Google Sheets API)]
```

### Estrutura de Pastas

```
ecommerce-price-monitor-etl/
├── python-embed/         # Python local e portátil (isolado do sistema global)
├── src/
│   ├── __init__.py
│   ├── extractor.py      # Camada E: Extração de dados (Playwright)
│   ├── transformer.py    # Camada T: Tratamento e limpeza (Pandas) (Em breve)
│   └── loader.py         # Camada L: Carga de dados (Google Sheets API) (Em breve)
├── config.py             # Configurações centralizadas (URLs, seletores CSS)
├── requirements.txt      # Dependências do projeto
└── README.md             # Documentação do projeto (esta vitrine)
```

---

## 🚀 Fase Atual: Camada de Extração Concluída (Fase 1)

A primeira etapa do projeto foi concluída com sucesso. Implementamos um extrator assíncrono de alto desempenho capaz de navegar por múltiplas páginas, realizar paginação dinâmica e lidar com carregamentos atrasados (*lazy loading*).

### Principais Diferenciais Técnicos da Extração
- **Playwright Assíncrono:** Uso da API `async_api` do Playwright para maior eficiência no consumo de recursos e velocidade de rede.
- **Simulação Humana:** Rolagens automáticas dinâmicas na página antes da coleta de dados para disparar recursos de *lazy loading*.
- **Seletores Flexíveis:** Configuração desacoplada em `config.py` facilitando a manutenção e alteração de alvos.
- **Anti-Truncamento de Títulos:** Extração inteligente do atributo `title` para garantir que os nomes dos produtos sejam coletados por completo.

---

## 🔧 Como Executar a Extração (Fase 1)

Para rodar o script de extração usando o Python local isolado do projeto:

```powershell
# Execute o teste do extrator (raspa as 3 primeiras páginas como amostra)
.\python-embed\python.exe src/extractor.py
```

### Amostra de Dados Extraídos:
```json
[
  {
    "title": "A Light in the Attic",
    "price": "£51.77",
    "rating": "Three",
    "stock": "In stock",
    "link": "http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
    "image": "http://books.toscrape.com/media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg"
  }
]
```
