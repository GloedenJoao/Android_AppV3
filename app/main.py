from datetime import date, datetime
from typing import Optional

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from . import models
from .database import Base, SessionLocal, engine
from .services import get_or_create_defaults, simulate_balances

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Gastos Mensais")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.middleware("http")
async def add_base_defaults(request: Request, call_next):
    db = SessionLocal()
    try:
        get_or_create_defaults(db)
    finally:
        db.close()
    response = await call_next(request)
    return response


@app.get("/", response_class=HTMLResponse)
async def page_one(request: Request, db: Session = Depends(get_db)):
    accounts = db.query(models.Account).order_by(models.Account.id).all()
    card = db.query(models.Card).first()
    salary = db.query(models.Salary).first()
    vales = db.query(models.Vale).order_by(models.Vale.id).all()
    return templates.TemplateResponse(
        "page_one.html",
        {
            "request": request,
            "accounts": accounts,
            "card": card,
            "salary": salary,
            "vales": vales,
        },
    )


@app.post("/accounts")
async def save_account(
    name: str = Form(...), balance: float = Form(...), account_id: Optional[int] = Form(None), db: Session = Depends(get_db)
):
    if account_id:
        account = db.query(models.Account).get(account_id)
        if not account:
            raise HTTPException(status_code=404, detail="Conta não encontrada")
        account.name = name
        account.balance = balance
    else:
        db.add(models.Account(name=name, type="cdb", balance=balance))
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.post("/current")
async def update_current(balance: float = Form(...), db: Session = Depends(get_db)):
    account = db.query(models.Account).filter_by(type="current").first()
    account.balance = balance
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.post("/card")
async def update_card(
    name: str = Form("Cartão de Crédito"), due_day: int = Form(...), invoice: float = Form(...), db: Session = Depends(get_db)
):
    card = db.query(models.Card).first()
    card.name = name
    card.due_day = due_day
    card.invoice = invoice
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.post("/salary")
async def update_salary(amount: float = Form(...), pay_day: int = Form(...), db: Session = Depends(get_db)):
    salary = db.query(models.Salary).first()
    salary.amount = amount
    salary.pay_day = pay_day
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.get("/simulation", response_class=HTMLResponse)
async def simulation_page(request: Request, days: int = 60, db: Session = Depends(get_db)):
    start = date.today()
    rows, accounts, vales = simulate_balances(db, start, days)
    transactions = db.query(models.Transaction).order_by(models.Transaction.date).all()
    transfers = db.query(models.Transfer).order_by(models.Transfer.date).all()
    card = db.query(models.Card).first()
    salary = db.query(models.Salary).first()
    return templates.TemplateResponse(
        "simulation.html",
        {
            "request": request,
            "rows": rows,
            "accounts": accounts,
            "vales": vales,
            "days": days,
            "transactions": transactions,
            "transfers": transfers,
            "card": card,
            "salary": salary,
            "today": start,
        },
    )


@app.post("/transactions")
async def add_transaction(
    description: str = Form(...),
    amount: float = Form(...),
    date_str: str = Form(...),
    target: str = Form(...),
    account_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
):
    tx_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    target_type = target
    vale_id = None
    account_ref = None

    if target == "vale_meal":
        vale_id = db.query(models.Vale).filter_by(code="meal").first().id
    elif target == "vale_food":
        vale_id = db.query(models.Vale).filter_by(code="food").first().id
    elif target == "cdb":
        account_ref = account_id
    db.add(
        models.Transaction(
            description=description,
            amount=amount,
            date=tx_date,
            target_type=target_type,
            account_id=account_ref,
            vale_id=vale_id,
        )
    )
    db.commit()
    return RedirectResponse(f"/simulation?days=60", status_code=303)


@app.post("/transfers")
async def add_transfer(
    description: str = Form(...),
    amount: float = Form(...),
    date_str: str = Form(...),
    from_account_id: int = Form(...),
    to_account_id: int = Form(...),
    db: Session = Depends(get_db),
):
    if from_account_id == to_account_id:
        raise HTTPException(status_code=400, detail="Origem e destino não podem ser iguais")
    from_account = db.query(models.Account).get(from_account_id)
    to_account = db.query(models.Account).get(to_account_id)
    if not from_account or not to_account:
        raise HTTPException(status_code=404, detail="Conta inválida")
    db.add(
        models.Transfer(
            description=description,
            amount=amount,
            date=datetime.strptime(date_str, "%Y-%m-%d").date(),
            from_account_id=from_account_id,
            to_account_id=to_account_id,
        )
    )
    db.commit()
    return RedirectResponse(f"/simulation?days=60", status_code=303)
