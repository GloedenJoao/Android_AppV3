# Webapp de Gastos Mensais (FastAPI)

Aplicação web em FastAPI para acompanhar contas, vales e cartão de crédito, simulando o saldo diário considerando salário, créditos automáticos e transações futuras. A interface utiliza tema escuro moderno para destacar entradas e saídas.

## Tecnologias
- Python + FastAPI
- SQLite com SQLAlchemy
- Jinja2 para templates e CSS customizado em tema escuro
- Uvicorn para desenvolvimento local

## Como instalar e executar
1. Crie e ative um ambiente virtual (ex.: `python -m venv .venv && source .venv/bin/activate`).
2. Instale as dependências: `pip install -r requirements.txt`.
3. Inicie o servidor: `uvicorn app.main:app --reload`.
4. Acesse em `http://localhost:8000`.

## Funcionalidades
### Página 1 – Configuração inicial
- Defina o saldo da **conta corrente**.
- Cadastre e edite **caixinhas de CDB** (nome e saldo).
- Configure **cartão de crédito** (nome, vencimento e fatura aberta).
- Informe **salário** e dia de pagamento (ajustado para o dia útil anterior quando cair em fim de semana).
- Visualize os dois **vales fixos** (Refeição e Alimentação) com crédito mensal automático no penúltimo dia útil; saldos são isolados e não participam de transferências.

### Página 2 – Simulação diária
- Cadastre **transações futuras** (conta corrente, caixinhas, vales ou cartão).
- Registre **transferências** apenas entre conta corrente e caixinhas.
- Veja uma **lista consolidada** de eventos futuros, incluindo salário, créditos dos vales e vencimento da fatura.
- Visualize a **tabela de simulação** dia a dia (60 dias por padrão, ajustável), com coloração verde/vermelho para valores positivos/negativos.
- Pagamento de fatura ocorre na data de vencimento, debitando a conta corrente e zerando a fatura.

## Atualizações
Sempre mantenha este README, `AGENTS.md` e `requirements.txt` sincronizados com mudanças no comportamento ou dependências do app.
