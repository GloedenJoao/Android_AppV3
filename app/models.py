from sqlalchemy import Column, Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .database import Base


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)  # current or cdb
    balance = Column(Float, default=0.0)

    outgoing_transfers = relationship(
        "Transfer", back_populates="from_account", foreign_keys="Transfer.from_account_id"
    )
    incoming_transfers = relationship(
        "Transfer", back_populates="to_account", foreign_keys="Transfer.to_account_id"
    )


class Card(Base):
    __tablename__ = "cards"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="Cartão de Crédito")
    due_day = Column(Integer, default=1)
    invoice = Column(Float, default=0.0)


class Salary(Base):
    __tablename__ = "salaries"

    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float, default=0.0)
    pay_day = Column(Integer, default=5)


class Vale(Base):
    __tablename__ = "vales"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, nullable=False)  # meal or food
    name = Column(String, nullable=False)
    monthly_credit = Column(Float, nullable=False)
    balance = Column(Float, default=0.0)

    transactions = relationship("Transaction", back_populates="vale")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    date = Column(Date, nullable=False)
    target_type = Column(String, nullable=False)  # current, cdb, card, vale_meal, vale_food
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    vale_id = Column(Integer, ForeignKey("vales.id"), nullable=True)

    account = relationship("Account")
    vale = relationship("Vale", back_populates="transactions")


class Transfer(Base):
    __tablename__ = "transfers"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    date = Column(Date, nullable=False)
    from_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    to_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)

    from_account = relationship("Account", foreign_keys=[from_account_id], back_populates="outgoing_transfers")
    to_account = relationship("Account", foreign_keys=[to_account_id], back_populates="incoming_transfers")
