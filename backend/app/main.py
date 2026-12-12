from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_, func, update, desc
from .database import Base, engine, get_db, SessionLocal
from . import models, schemas
from .config import settings
from .security import hash_password, verify_password, create_access_token, get_current_user

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.query(models.User).filter_by(username=settings.admin_username).first():
            db.add(models.User(username=settings.admin_username, password_hash=hash_password(settings.admin_password), role="admin"))
            db.commit()
        if db.query(models.Product).count() == 0:
            supplier = models.Supplier(name="Apex Wholesale", contact_person="Demo Supplier", email="supplier@example.com", phone="9876543210")
            db.add(supplier); db.flush()
            db.add_all([
                models.Product(sku="SKU-1001", name="Wireless Mouse", category="Electronics", unit_price=599, quantity=24, reorder_level=8, supplier_id=supplier.id),
                models.Product(sku="SKU-1002", name="Keyboard", category="Electronics", unit_price=999, quantity=6, reorder_level=10, supplier_id=supplier.id),
                models.Product(sku="SKU-1003", name="A4 Paper Pack", category="Stationery", unit_price=250, quantity=42, reorder_level=12, supplier_id=supplier.id),
                models.Product(sku="SKU-1004", name="USB-C Cable", category="Accessories", unit_price=299, quantity=4, reorder_level=10, supplier_id=supplier.id),
            ])
            db.commit()
    finally:
        db.close()
    yield

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health():
    return {"status": "ok", "application": settings.app_name}

@app.post("/api/auth/login", response_model=schemas.TokenOut)
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(username=data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    return {"access_token": create_access_token(user.username), "token_type": "bearer"}

@app.get("/api/auth/me")
def me(user=Depends(get_current_user)):
    return {"id": user.id, "username": user.username, "role": user.role}

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db), user=Depends(get_current_user)):
    products = db.query(models.Product).filter_by(is_active=True).all()
    return {
        "total_products": len(products),
        "total_units": sum(p.quantity for p in products),
        "inventory_value": round(sum(p.quantity * p.unit_price for p in products), 2),
        "low_stock_count": sum(1 for p in products if p.quantity <= p.reorder_level),
        "low_stock_products": [{"id": p.id, "sku": p.sku, "name": p.name, "quantity": p.quantity, "reorder_level": p.reorder_level} for p in products if p.quantity <= p.reorder_level],
        "recent_transactions": [transaction_dict(t, db) for t in db.query(models.StockTransaction).order_by(desc(models.StockTransaction.created_at)).limit(8).all()]
    }

def transaction_dict(t, db):
    p = db.get(models.Product, t.product_id)
    return {"id": t.id, "product_id": t.product_id, "product_name": p.name if p else "Deleted product", "transaction_type": t.transaction_type, "quantity": t.quantity, "stock_before": t.stock_before, "stock_after": t.stock_after, "reference": t.reference, "created_at": t.created_at}

@app.get("/api/products", response_model=list[schemas.ProductOut])
def list_products(search: str = "", category: str = "", low_stock: bool = False, db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(models.Product).filter_by(is_active=True)
    if search:
        term = f"%{search}%"
        q = q.filter(or_(models.Product.name.ilike(term), models.Product.sku.ilike(term), models.Product.category.ilike(term)))
    if category:
        q = q.filter(models.Product.category == category)
    items = q.order_by(models.Product.name).all()
    return [p for p in items if not low_stock or p.quantity <= p.reorder_level]

@app.post("/api/products", response_model=schemas.ProductOut, status_code=201)
def create_product(data: schemas.ProductIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if db.query(models.Product).filter_by(sku=data.sku).first():
        raise HTTPException(409, "SKU already exists")
    if data.supplier_id and not db.get(models.Supplier, data.supplier_id):
        raise HTTPException(404, "Supplier not found")
    p = models.Product(**data.model_dump())
    db.add(p); db.commit(); db.refresh(p)
    return p

@app.patch("/api/products/{product_id}", response_model=schemas.ProductOut)
def update_product(product_id: int, data: schemas.ProductUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    p = db.get(models.Product, product_id)
    if not p: raise HTTPException(404, "Product not found")
    changes = data.model_dump(exclude_unset=True)
    if "sku" in changes and db.query(models.Product).filter(models.Product.sku == changes["sku"], models.Product.id != product_id).first():
        raise HTTPException(409, "SKU already exists")
    if changes.get("supplier_id") and not db.get(models.Supplier, changes["supplier_id"]):
        raise HTTPException(404, "Supplier not found")
    for k, v in changes.items(): setattr(p, k, v)
    db.commit(); db.refresh(p)
    return p

@app.delete("/api/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    p = db.get(models.Product, product_id)
    if not p: raise HTTPException(404, "Product not found")
    p.is_active = False
    db.commit()
    return {"message": "Product archived"}

@app.get("/api/suppliers", response_model=list[schemas.SupplierOut])
def list_suppliers(search: str = "", db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(models.Supplier)
    if search: q = q.filter(models.Supplier.name.ilike(f"%{search}%"))
    return q.order_by(models.Supplier.name).all()

@app.post("/api/suppliers", response_model=schemas.SupplierOut, status_code=201)
def create_supplier(data: schemas.SupplierIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    s = models.Supplier(**data.model_dump()); db.add(s); db.commit(); db.refresh(s); return s

@app.patch("/api/suppliers/{supplier_id}", response_model=schemas.SupplierOut)
def update_supplier(supplier_id: int, data: schemas.SupplierIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    s = db.get(models.Supplier, supplier_id)
    if not s: raise HTTPException(404, "Supplier not found")
    for k,v in data.model_dump().items(): setattr(s,k,v)
    db.commit(); db.refresh(s); return s

@app.delete("/api/suppliers/{supplier_id}")
def delete_supplier(supplier_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    s = db.get(models.Supplier, supplier_id)
    if not s: raise HTTPException(404, "Supplier not found")
    if db.query(models.Product).filter_by(supplier_id=supplier_id, is_active=True).first():
        raise HTTPException(409, "Supplier is linked to active products")
    db.delete(s); db.commit(); return {"message": "Supplier deleted"}

def move_stock(data, direction, db):
    p = db.get(models.Product, data.product_id)
    if not p or not p.is_active: raise HTTPException(404, "Active product not found")
    if direction == "OUT" and p.quantity < data.quantity:
        raise HTTPException(409, f"Insufficient stock. Available quantity: {p.quantity}")
    before = p.quantity
    # Conditional SQL update prevents concurrent issues from taking stock below zero.
    condition = models.Product.id == p.id
    if direction == "OUT": condition = condition & (models.Product.quantity >= data.quantity)
    result = db.execute(update(models.Product).where(condition).values(quantity=models.Product.quantity + (data.quantity if direction == "IN" else -data.quantity)))
    if result.rowcount != 1:
        db.rollback(); raise HTTPException(409, "Stock changed during this request; refresh and retry")
    after = before + (data.quantity if direction == "IN" else -data.quantity)
    t = models.StockTransaction(product_id=p.id, transaction_type=direction, quantity=data.quantity, stock_before=before, stock_after=after, reference=data.reference, notes=data.notes, supplier_id=data.supplier_id)
    db.add(t)
    try:
        db.commit()
    except Exception:
        db.rollback(); raise HTTPException(400, "Stock movement could not be saved")
    db.refresh(t)
    return {"message": "Stock updated successfully", "transaction": transaction_dict(t, db)}

@app.post("/api/stock/receipt")
def stock_receipt(data: schemas.StockMovementIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if data.supplier_id and not db.get(models.Supplier, data.supplier_id): raise HTTPException(404, "Supplier not found")
    return move_stock(data, "IN", db)

@app.post("/api/stock/issue")
def stock_issue(data: schemas.StockMovementIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return move_stock(data, "OUT", db)

@app.get("/api/transactions")
def transactions(search: str = "", transaction_type: str = "", db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(models.StockTransaction).order_by(desc(models.StockTransaction.created_at))
    if transaction_type in ("IN", "OUT"): q = q.filter_by(transaction_type=transaction_type)
    rows = q.limit(500).all()
    result = [transaction_dict(t, db) for t in rows]
    if search: result = [r for r in result if search.lower() in r["product_name"].lower() or search.lower() in (r["reference"] or "").lower()]
    return result
