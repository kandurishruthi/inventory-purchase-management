import os
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://inventory_user:inventory_password@localhost:5433/inventory_test")
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["ADMIN_PASSWORD"] = "TestAdmin@123"

from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)

def token():
    # lifespan seeds admin when the test client context is entered
    with TestClient(app) as c:
        r = c.post("/api/auth/login", json={"username":"admin","password":"TestAdmin@123"})
        assert r.status_code == 200
        return r.json()["access_token"]

def test_login_and_stock_flow():
    with TestClient(app) as c:
        login = c.post("/api/auth/login", json={"username":"admin","password":"TestAdmin@123"})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        supplier = c.post("/api/suppliers", json={"name":"Test Supplier"}, headers=headers)
        assert supplier.status_code == 201
        product = c.post("/api/products", json={"sku":"T-1","name":"Test Item","quantity":5,"reorder_level":2,"supplier_id":supplier.json()["id"]}, headers=headers)
        assert product.status_code == 201
        pid = product.json()["id"]
        issue = c.post("/api/stock/issue", json={"product_id":pid,"quantity":3}, headers=headers)
        assert issue.status_code == 200
        assert issue.json()["transaction"]["stock_after"] == 2
        denied = c.post("/api/stock/issue", json={"product_id":pid,"quantity":3}, headers=headers)
        assert denied.status_code == 409
        receipt = c.post("/api/stock/receipt", json={"product_id":pid,"quantity":4,"supplier_id":supplier.json()["id"]}, headers=headers)
        assert receipt.status_code == 200
        assert receipt.json()["transaction"]["stock_after"] == 6
        history = c.get("/api/transactions", headers=headers)
        assert len(history.json()) == 2
