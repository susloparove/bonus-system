from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import User, Client, Bonus, Transaction
from auth import verify_password, create_token, hash_password
from jose import jwt, JWTError
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from seed import run as seed_run
from schemas import LoginSchema, ClientCreate, BonusAccrual, BonusWriteoff
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()
SECRET = "SECRET_KEY"

# --- DB INIT ---
Base.metadata.create_all(bind=engine)


@app.on_event("startup")
def startup():
    seed_run()


# --- DB SESSION ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- AUTH ---
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(credentials.credentials, SECRET, algorithms=["HS256"])
        user = db.query(User).filter(User.phone == payload["phone"]).first()

        if not user:
            raise HTTPException(401, "Invalid token")

        return user

    except JWTError:
        raise HTTPException(401, "Invalid token")


def require_role(roles: list):
    def checker(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(403, "Forbidden")
        return user
    return checker


# --- HELPERS ---
def normalize_phone(phone: str):
    return phone.replace(" ", "").replace("+", "")


def get_client_or_404(db, phone):
    phone = normalize_phone(phone)
    client = db.query(Client).filter(Client.phone == phone).first()
    if not client:
        raise HTTPException(404, "Client not found")
    return client


# --- LOGIN ---
@app.post("/auth/login")
def login(data: LoginSchema, db: Session = Depends(get_db)):
    phone = normalize_phone(data.phone)

    print("LOGIN TRY:", phone, data.password)

    user = db.query(User).filter(User.phone == phone).first()

    if not user:
        print("? USER NOT FOUND")
        raise HTTPException(401, "Invalid credentials")

    if not verify_password(data.password, user.password):
        print("? WRONG PASSWORD")
        raise HTTPException(401, "Invalid credentials")

    print("? LOGIN SUCCESS")

    token = create_token({"phone": user.phone, "role": user.role})
    return {"access_token": token}


# =====================================================
# CLIENT CREATE (FIXED)
# =====================================================
@app.post("/client")
def create_client(
    data: ClientCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["seller", "admin"]))
):
    phone = normalize_phone(data.phone)
    name = data.name

    if db.query(Client).filter(Client.phone == phone).first():
        raise HTTPException(400, "Client already exists")

    # --- создаём клиента ---
    client = Client(phone=phone, name=name)
    db.add(client)
    db.commit()
    db.refresh(client)

    # --- бонус ---
    bonus = Bonus(client_id=client.id, balance=0)
    db.add(bonus)

    # --- пароль = последние 4 цифры ---
    default_password = phone[-4:]

    print("CLIENT CREATED:", phone)
    print("DEFAULT PASSWORD:", default_password)

    # --- создаём user ---
    new_user = User(
        phone=phone,
        name=name,
        password=hash_password(default_password),
        role="client"
    )

    db.add(new_user)
    db.commit()

    return {
        "status": "created",
        "default_password": default_password
    }


# --- BONUS BALANCE ---
@app.get("/bonus/{phone}")
def get_bonus(
    phone: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    client = get_client_or_404(db, phone)

    if user.role == "client" and user.phone != client.phone:
        raise HTTPException(403, "Forbidden")

    bonus = db.query(Bonus).filter(Bonus.client_id == client.id).first()

    return {
        "balance": bonus.balance,
        "name": client.name
    }


# --- ACCRUAL ---
@app.post("/bonus/accrual")
def accrual(
    data: BonusAccrual,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["seller", "admin"]))
):
    client = get_client_or_404(db, data.phone)

    bonus = db.query(Bonus).filter(Bonus.client_id == client.id).first()
    bonus.balance += data.bonus_amount

    trx = Transaction(
        client_id=client.id,
        type="accrual",
        amount=data.amount,
        bonus_amount=data.bonus_amount
    )

    db.add(trx)
    db.commit()

    return {"status": "ok", "balance": bonus.balance}


# --- WRITEOFF ---
@app.post("/bonus/writeoff")
def writeoff(
    data: BonusWriteoff,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["seller", "admin"]))
):
    client = get_client_or_404(db, data.phone)

    bonus = db.query(Bonus).filter(Bonus.client_id == client.id).first()

    if bonus.balance < data.bonus_amount:
        raise HTTPException(400, "Not enough bonuses")

    bonus.balance -= data.bonus_amount

    trx = Transaction(
        client_id=client.id,
        type="writeoff",
        amount=0,
        bonus_amount=data.bonus_amount
    )

    db.add(trx)
    db.commit()

    return {"status": "ok", "balance": bonus.balance}


# --- HISTORY ---
@app.get("/bonus/history/{phone}")
def history(
    phone: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    client = get_client_or_404(db, phone)

    if user.role == "client" and user.phone != client.phone:
        raise HTTPException(403, "Forbidden")

    txs = db.query(Transaction).filter(
        Transaction.client_id == client.id
    ).order_by(Transaction.created_at.desc()).all()

    return [
        {
            "type": t.type,
            "amount": t.amount,
            "bonus": t.bonus_amount,
            "date": t.created_at
        }
        for t in txs
    ]


# --- CHANGE PASSWORD ---
@app.post("/change-password")
def change_password(
    data: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    old_password = data.get("old_password")
    new_password = data.get("new_password")

    if not verify_password(old_password, user.password):
        raise HTTPException(400, "Wrong old password")

    user.password = hash_password(new_password)
    db.commit()

    return {"status": "password changed"}


# --- ME ---
@app.get("/me")
def me(user: User = Depends(get_current_user)):
    return {
        "phone": user.phone,
        "name": user.name,
        "role": user.role
    }


# --- MY HISTORY ---
@app.get("/me/history")
def my_history(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["client"]))
):
    client = db.query(Client).filter(Client.phone == user.phone).first()

    if not client:
        raise HTTPException(404, "Client not found")

    txs = db.query(Transaction).filter(
        Transaction.client_id == client.id
    ).all()

    return [
        {
            "type": t.type,
            "amount": t.amount,
            "bonus": t.bonus_amount,
            "date": t.created_at
        }
        for t in txs
    ]

@app.post("/users")
def create_user(
    data: dict,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["admin"]))
):

    if db.query(User).filter(User.phone == data["phone"]).first():
        raise HTTPException(400, "User already exists")

    new_user = User(
        phone=normalize_phone(data["phone"]),
        name=data["name"],
        role=data["role"],
        password=hash_password(data["password"])
    )

    db.add(new_user)
    db.commit()

    return {"status": "created"}

@app.get("/report")
def report(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["admin"]))
):
    clients = db.query(Client).all()

    result = []
    total_bonus = 0
    total_operations = 0

    for c in clients:
        bonus = db.query(Bonus).filter(Bonus.client_id == c.id).first()

        txs = db.query(Transaction).filter(
            Transaction.client_id == c.id
        ).all()

        total_bonus += bonus.balance
        total_operations += len(txs)

        result.append({
            "phone": c.phone,
            "name": c.name,
            "balance": bonus.balance,
            "operations": len(txs)
        })

    return {
        "clients": result,
        "total_bonus": total_bonus,
        "total_operations": total_operations
    }