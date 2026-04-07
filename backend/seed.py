from models import User
from database import SessionLocal
from auth import hash_password


def run():
    db = SessionLocal()

    if db.query(User).count() > 0:
        print("? Seed already exists")
        return

    # --- я¬Ќќ строки ---
    admin_phone = "7777"
    admin_password = "7777"

    seller_phone = "1111"
    seller_password = "1111"

    print("ADMIN PASS:", admin_password, type(admin_password))
    print("SELLER PASS:", seller_password, type(seller_password))

    db.add(User(
        phone=admin_phone,
        name="Admin",  # 
        password=hash_password(admin_password),
        role="admin"
    ))

    db.add(User(
        phone=seller_phone,
        name="Seller",  # 
        password=hash_password(seller_password),
        role="seller"
    ))

    db.commit()
    print("? Seed created")