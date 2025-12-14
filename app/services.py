from datetime import date, datetime, timedelta
from typing import Dict, List

from sqlalchemy.orm import Session

from . import models


def get_penultimate_business_day(target_date: date) -> date:
    first_of_next_month = (target_date.replace(day=1) + timedelta(days=32)).replace(day=1)
    last_of_month = first_of_next_month - timedelta(days=1)
    current = last_of_month
    business_days = 0
    while business_days < 2:
        if current.weekday() < 5:
            business_days += 1
            if business_days == 2:
                return current
        current -= timedelta(days=1)
    return current


def adjust_salary_day(pay_day: int, reference: date) -> date:
    tentative = reference.replace(day=min(pay_day, 28))  # avoid invalid dates
    if pay_day > 28:
        # allow going to next month when needed
        try:
            tentative = reference.replace(day=pay_day)
        except ValueError:
            next_month = (reference.replace(day=1) + timedelta(days=32)).replace(day=1)
            tentative = next_month.replace(day=pay_day)
    while tentative.weekday() >= 5:
        tentative -= timedelta(days=1)
    return tentative


def get_or_create_defaults(db: Session) -> None:
    current = db.query(models.Account).filter_by(type="current").first()
    if not current:
        db.add(models.Account(name="Conta Corrente", type="current", balance=0.0))
    if db.query(models.Card).first() is None:
        db.add(models.Card(name="Cartão de Crédito", due_day=1, invoice=0.0))
    if db.query(models.Salary).first() is None:
        db.add(models.Salary(amount=0.0, pay_day=5))
    for code, name, monthly in [
        ("meal", "Vale Refeição", 1236.40),
        ("food", "Vale Alimentação", 974.16),
    ]:
        if db.query(models.Vale).filter_by(code=code).first() is None:
            db.add(models.Vale(code=code, name=name, monthly_credit=monthly, balance=0.0))
    db.commit()


def collect_events(db: Session, start: date, days: int):
    salary = db.query(models.Salary).first()
    card = db.query(models.Card).first()
    vales = db.query(models.Vale).all()

    # user items
    transactions = db.query(models.Transaction).all()
    transfers = db.query(models.Transfer).all()

    salary_date = adjust_salary_day(salary.pay_day, start)
    events: Dict[date, List[dict]] = {}

    def add_event(day: date, payload: dict):
        events.setdefault(day, []).append(payload)

    for tx in transactions:
        add_event(tx.date, {"type": "transaction", "item": tx})

    for mv in transfers:
        add_event(mv.date, {"type": "transfer", "item": mv})

    add_event(salary_date, {"type": "salary", "amount": salary.amount})

    for val in vales:
        credit_day = get_penultimate_business_day(start)
        if credit_day < start:
            next_month = (start.replace(day=1) + timedelta(days=32)).replace(day=1)
            credit_day = get_penultimate_business_day(next_month)
        add_event(credit_day, {"type": "vale_credit", "vale": val})

    due_date = start.replace(day=min(card.due_day, 28))
    if card.due_day > 28:
        try:
            due_date = start.replace(day=card.due_day)
        except ValueError:
            next_month = (start.replace(day=1) + timedelta(days=32)).replace(day=1)
            due_date = next_month.replace(day=card.due_day)
    add_event(due_date, {"type": "card_due", "card": card})

    timeline = []
    current_day = start
    for _ in range(days):
        day_events = events.get(current_day, [])
        timeline.append((current_day, day_events))
        current_day += timedelta(days=1)
    return timeline


def simulate_balances(db: Session, start: date, days: int):
    get_or_create_defaults(db)
    accounts = db.query(models.Account).all()
    card = db.query(models.Card).first()
    vales = {v.code: v for v in db.query(models.Vale).all()}

    balances = {a.id: a.balance for a in accounts}
    vale_balances = {k: v.balance for k, v in vales.items()}
    card_invoice = card.invoice

    timeline = collect_events(db, start, days)
    daily_rows = []

    for day, events in timeline:
        for ev in events:
            if ev["type"] == "transaction":
                tx: models.Transaction = ev["item"]
                if tx.target_type == "current":
                    balances[get_current_account_id(accounts)] += tx.amount
                elif tx.target_type == "card":
                    card_invoice += tx.amount
                elif tx.target_type == "vale_meal":
                    vale_balances["meal"] += tx.amount
                elif tx.target_type == "vale_food":
                    vale_balances["food"] += tx.amount
                elif tx.target_type == "cdb" and tx.account_id:
                    balances[tx.account_id] += tx.amount
            elif ev["type"] == "transfer":
                mv: models.Transfer = ev["item"]
                balances[mv.from_account_id] -= mv.amount
                balances[mv.to_account_id] += mv.amount
            elif ev["type"] == "salary":
                balances[get_current_account_id(accounts)] += ev["amount"]
            elif ev["type"] == "vale_credit":
                val = ev["vale"]
                vale_balances[val.code] += val.monthly_credit
            elif ev["type"] == "card_due":
                balances[get_current_account_id(accounts)] -= card_invoice
                card_invoice = 0

        daily_rows.append(
            {
                "date": day,
                "accounts": {a.id: balances[a.id] for a in accounts},
                "vales": dict(vale_balances),
                "card_invoice": card_invoice,
            }
        )
    return daily_rows, accounts, vales


def get_current_account_id(accounts: List[models.Account]) -> int:
    current = next((a for a in accounts if a.type == "current"), None)
    if not current:
        raise RuntimeError("Conta corrente não configurada")
    return current.id
