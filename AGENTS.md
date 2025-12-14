# Instruções para agentes de IA

## Estrutura e arquivos chave
- A aplicação está em `app/`, com `main.py` como ponto de entrada FastAPI.
- Templates HTML ficam em `app/templates/`, e assets em `app/static/`.
- Modelos e serviços de simulação estão em `app/models.py` e `app/services.py`.
- O banco usa SQLite (`data.db`) configurado em `app/database.py`.

## Modelo de dados
- `Account`: conta corrente ou caixinhas de CDB (`type` = `current` ou `cdb`), com saldo.
- `Card`: cartão de crédito padrão com `due_day` e `invoice` aberta.
- `Salary`: valor e `pay_day` para crédito (ajustado para o dia útil anterior quando necessário).
- `Vale`: registros fixos para vale refeição (1236,40) e vale alimentação (974,16); saldo isolado.
- `Transaction`: eventos futuros por data; `target_type` indica destino (`current`, `cdb`, `card`, `vale_meal`, `vale_food`).
- `Transfer`: movimentações entre conta corrente e caixinhas.

## Regras de negócio
- Salário cai no dia informado ou no dia útil anterior se cair em final de semana.
- Vales recebem crédito no penúltimo dia útil do mês, não participam de transferências e não misturam saldo.
- Simulação diária aplica eventos na ordem: transações, transferências, salário, crédito de vales, pagamento da fatura (no vencimento, desconta da conta corrente e zera a fatura).

## Manutenção
- Sempre atualizar `README.md`, `AGENTS.md` e `requirements.txt` ao alterar funcionalidades ou dependências.
- Prefira lógicas bem comentadas em `app/services.py` ao mexer na simulação.
- Novas colunas na tabela de simulação devem ser refletidas nos templates e na lógica de `simulate_balances`.
