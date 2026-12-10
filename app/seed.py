from sqlalchemy import func, select

from .database import SessionLocal
from .models import Product, Role, User
from .security import hash_password

DEMO_USERS = (
    ("admin@example.com", "Alice Admin", "Admin@123", Role.ADMIN),
    ("user@example.com", "Uma User", "User@123", Role.USER),
)

DEMO_PRODUCTS = (
    ("Laptop", "14-inch ultrabook", 999.99, 15),
    ("Wireless Mouse", "2.4 GHz optical mouse", 24.5, 120),
    ("Mechanical Keyboard", "Tenkeyless, blue switches", 89.0, 40),
)


def seed() -> None:
    """Fill an empty database with two demo users and three products. Never touches existing rows."""
    with SessionLocal() as db:
        if db.scalar(select(func.count(User.id))) == 0:
            db.add_all(
                User(email=email, full_name=name, password_hash=hash_password(password), role=role)
                for email, name, password, role in DEMO_USERS
            )
        if db.scalar(select(func.count(Product.id))) == 0:
            db.add_all(
                Product(name=name, description=description, price=price, quantity=quantity)
                for name, description, price, quantity in DEMO_PRODUCTS
            )
        db.commit()
