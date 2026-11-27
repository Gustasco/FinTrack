import csv
import io
import os
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, Numeric, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session

engine = create_engine(os.getenv('DATABASE_URL', 'sqlite:///./fintrack.db'))

class Base(DeclarativeBase):
    pass

class Transaction(Base):
    __tablename__ = 'transactions'
    id = Column(Integer, primary_key=True)
    description = Column(String(200), nullable=False)
    amount = Column(Numeric(16, 2), nullable=False)
    kind = Column(String(10), nullable=False)
    category = Column(String(60), nullable=False)
    date = Column(String(10), nullable=False)

class Budget(Base):
    __tablename__ = 'budgets'
    id = Column(Integer, primary_key=True)
    category = Column(String(60), unique=True, nullable=False)
    amount = Column(Numeric(16, 2), nullable=False)

class Debt(Base):
    __tablename__ = 'debts'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    amount = Column(Numeric(16, 2), nullable=False)
    payment = Column(Numeric(16, 2), nullable=False)

class TransactionInput(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    kind: Literal['income', 'expense']
    category: str = Field(min_length=1, max_length=60)
    date: date

class BudgetInput(BaseModel):
    category: str = Field(min_length=1, max_length=60)
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)

class DebtInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    payment: Decimal = Field(gt=0, max_digits=16, decimal_places=2)

class CSVInput(BaseModel):
    content: str = Field(max_length=2_000_000)

Base.metadata.create_all(engine)
app = FastAPI(title='FinTrack API', version='1.0.0')
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173'], allow_methods=['*'], allow_headers=['*'])

def record(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}

@app.get('/api/data')
def data():
    with Session(engine) as session:
        return {name: [record(r) for r in session.scalars(select(model))] for name, model in [('transactions', Transaction), ('budgets', Budget), ('debts', Debt)]}

@app.post('/api/transactions', status_code=201)
def add_transaction(body: TransactionInput):
    with Session(engine) as session:
        row = Transaction(**body.model_dump(exclude={'date'}), date=body.date.isoformat())
        session.add(row)
        session.commit()
        session.refresh(row)
        return record(row)

@app.delete('/api/transactions/{item_id}', status_code=204)
def delete_transaction(item_id: int):
    with Session(engine) as session:
        row = session.get(Transaction, item_id)
        if row is None:
            raise HTTPException(404, 'Movimiento no encontrado')
        session.delete(row)
        session.commit()
    return Response(status_code=204)

@app.post('/api/budgets')
def save_budget(body: BudgetInput):
    with Session(engine) as session:
        row = session.scalar(select(Budget).where(Budget.category == body.category))
        if row:
            row.amount = body.amount
        else:
            row = Budget(**body.model_dump())
            session.add(row)
        session.commit()
        session.refresh(row)
        return record(row)

@app.post('/api/debts', status_code=201)
def add_debt(body: DebtInput):
    with Session(engine) as session:
        row = Debt(**body.model_dump())
        session.add(row)
        session.commit()
        session.refresh(row)
        return record(row)

@app.post('/api/import')
def import_csv(body: CSVInput):
    try:
        reader = csv.DictReader(io.StringIO(body.content.lstrip('\ufeff')))
        required = {'description', 'amount', 'kind', 'category', 'date'}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError('Columnas requeridas: description,amount,kind,category,date')
        rows = []
        for index, raw in enumerate(reader, 2):
            try:
                parsed = TransactionInput.model_validate(raw)
                rows.append(Transaction(**parsed.model_dump(exclude={'date'}), date=parsed.date.isoformat()))
            except Exception:
                raise ValueError(f'Fila {index}: revisa fecha (AAAA-MM-DD), monto positivo y tipo (income/expense).')
        if not rows:
            raise ValueError('El archivo no contiene movimientos.')
        with Session(engine) as session:
            session.add_all(rows)
            session.commit()
        return {'imported': len(rows)}
    except ValueError as error:
        raise HTTPException(422, str(error))

@app.post('/api/demo', status_code=201)
def seed_demo():
    with Session(engine) as session:
        if session.scalar(select(Transaction.id).limit(1)):
            raise HTTPException(409, 'La base ya contiene movimientos.')
        today = date.today()
        for offset in range(6):
            month_index = today.year * 12 + today.month - 1 - offset
            year, month = divmod(month_index, 12)
            for description, amount, kind, category, day in [('Sueldo mensual', 1850000, 'income', 'Sueldo', 1), ('Proyecto freelance', 250000 + offset * 15000, 'income', 'Freelance', 3), ('Arriendo', 520000, 'expense', 'Hogar', 5), ('Supermercado', 180000 + offset * 9000, 'expense', 'Alimentación', 8), ('Transporte', 65000, 'expense', 'Transporte', 10), ('Restaurantes y ocio', 95000 + offset * 20000, 'expense', 'Ocio', 12)]:
                session.add(Transaction(description=description, amount=amount, kind=kind, category=category, date=date(year, month + 1, min(day, today.day) if offset == 0 else day).isoformat()))
        for category, amount in [('Hogar', 650000), ('Alimentación', 250000), ('Transporte', 100000), ('Ocio', 150000)]:
            if not session.scalar(select(Budget).where(Budget.category == category)):
                session.add(Budget(category=category, amount=amount))
        session.add(Debt(name='Crédito de estudios', amount=2400000, payment=120000))
        session.commit()
    return {'ok': True}
