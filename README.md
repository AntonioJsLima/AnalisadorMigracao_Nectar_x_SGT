# Analisador de Integração e Conciliação Nectar CRM x SGT

Automação para auditar propostas e atendimentos entre o **Nectar CRM** e o **SGT**, identificar divergências e falhas de integração, acompanhar sua resolução e disponibilizar dados para análise no Power BI.

O projeto reúne três frentes em um único fluxo: **análise de dados**, **notificação de falhas** e **Business Intelligence**.

## O problema

Quando informações de propostas e atendimentos circulam entre sistemas diferentes, inconsistências podem passar despercebidas ou exigir conferência manual. Isso dificulta identificar falhas, acompanhar sua correção e entender o comportamento da integração ao longo do tempo.

Este projeto automatiza parte desse trabalho, comparando os dados disponíveis nas duas fontes e organizando os resultados para acompanhamento operacional e analítico.

## As três frentes

### 1. Análise e conciliação de dados

O pipeline extrai dados do Nectar CRM e do SGT, normaliza campos usados na comparação e avalia as propostas conforme regras de negócio.

Entre os resultados da auditoria estão:

- Propostas conciliadas;
- Propostas sem atendimento correspondente no SGT;
- Divergências de valor;
- Casos em que o valor do SGT é superior ao valor do Nectar, classificados como `SGT_MAIOR_ADITIVO`.

A classificação `SGT_MAIOR_ADITIVO` é tratada como sucesso de conciliação, conforme a regra definida para o processo.

### 2. Notificação e acompanhamento de falhas

As inconsistências são acompanhadas ao longo das execuções. O projeto mantém o ciclo de vida das ocorrências, distinguindo falhas em carência, falhas notificadas e falhas resolvidas.

Os alertas são preparados em arquivos JSON para integração com o **Power Automate**. Dessa forma, a automação pode comunicar novas ocorrências e apoiar o acompanhamento de falhas já identificadas.

### 3. Business Intelligence

Os resultados são exportados em CSV para consumo no **Power BI**. O modelo de saída contempla:

- **Fato de conciliação:** propostas auditadas, dados comparados e status da auditoria;
- **Histórico de inconsistências:** falhas, situação e informações usadas no acompanhamento;
- **Histórico de execuções:** totais auditados, conciliados e com falhas, além da taxa de sucesso por data.

O histórico de execuções permite acompanhar tendências e comparar os resultados entre diferentes rodadas do pipeline.

## Fluxo do projeto

```text
Nectar CRM ─┐
            ├─> Extração e normalização ─> Conciliação ─> Ciclo de vida das falhas
SGT ────────┘                                                    │
                               ┌─────────────────────────────────┴────────────┐
                               v                                              v
                    JSON para Power Automate                       CSVs para Power BI
```

## Regras e decisões de negócio

- Os códigos de proposta são normalizados para permitir comparação entre fontes.
- Os nomes de serviço passam por normalização antes das verificações.
- As divergências são classificadas para facilitar análise e priorização.
- `SGT_MAIOR_ADITIVO` conta como conciliação bem-sucedida.
- A taxa de sucesso é calculada com base nas propostas conciliadas, incluindo `SGT_MAIOR_ADITIVO`.
- Quando não há propostas auditadas em uma execução, a taxa de sucesso permanece vazia.
- Serviços explicitamente retirados do escopo podem ser excluídos da auditoria e do histórico, conforme a configuração vigente.

## Arquitetura do código

```text
.
├── config/
│   ├── scheduler_config.json   # Configuração do agendamento e das fontes
│   └── settings.py             # Caminhos, parâmetros e regras de negócio
├── src/
│   ├── extractors.py           # Leitura e normalização das fontes
│   ├── reconciler.py           # Comparação e classificação dos resultados
│   ├── state_manager.py        # Histórico e ciclo de vida das falhas
│   ├── notifier.py             # Preparação dos dados para notificação
│   └── exporter.py             # Exportação das bases para BI
├── data/                       # Dados operacionais e saídas locais
├── logs/                       # Registros de execução
├── main.py                     # Orquestração do pipeline
└── requirements.txt            # Dependências Python
```

## Tecnologias

- **Python** para orquestração e regras da auditoria;
- **pandas** para leitura, transformação e comparação de dados;
- **CSV e JSON** como formatos de integração e intercâmbio;
- **Power Automate** para apoiar o envio de notificações;
- **Power BI** para visualização e análise dos resultados.

## Agendamento

O pipeline possui configuração para execução agendada e também aceita execução manual forçada. O agendamento, o horário e os caminhos das fontes são definidos na configuração do projeto.

## Segurança e publicação

As fontes operacionais podem conter dados de clientes e informações internas. Para publicar este projeto em um portfólio:

- Não inclua dados reais, arquivos de saída, logs ou credenciais;
- Substitua exemplos por dados sintéticos ou anonimizados;
- Remova caminhos de rede, endereços de e-mail e identificadores internos;
- Mantenha tokens e configurações locais fora do controle de versão.

## Sobre o projeto

Projeto desenvolvido para demonstrar como uma rotina de integração pode combinar **qualidade de dados**, **tratamento operacional de falhas** e **análise histórica** em um fluxo automatizado.
