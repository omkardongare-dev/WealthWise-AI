from datetime import datetime
import base64
import binascii
from io import BytesIO
from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from PIL import Image, ImageOps, UnidentifiedImageError
from app.core.config import settings
from app.database import Base, engine, get_db, migrate_profile_columns
from app import models, schemas
from app.security import hash_password, verify_password, create_access_token, get_current_user, require_admin
from app.ai.services import categorize_transaction, anomaly_check, expense_forecast, financial_health
from app.ai.gemini import ask_gemini

Base.metadata.create_all(bind=engine)
migrate_profile_columns()
app = FastAPI(title=settings.app_name, version="3.0.0", description="WealthWise AI personal finance platform API")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
api = "/api/v1"

@app.get("/health")
def health():
    return {"status": "healthy", "application": settings.app_name}

@app.post(api + "/auth/register", response_model=schemas.TokenOut)
def register(payload: schemas.RegisterIn, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(409, "An account with this email already exists")
    user = models.User(name=payload.name, email=email, hashed_password=hash_password(payload.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token": create_access_token(user.id, user.token_version), "user": user}

@app.post(api + "/auth/login", response_model=schemas.TokenOut)
def login(payload: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_access_token(user.id, user.token_version), "user": user}

@app.get(api + "/auth/me", response_model=schemas.UserOut)
def me(user=Depends(get_current_user)):
    return user

@app.patch(api + "/auth/me", response_model=schemas.UserOut)
def update_profile(payload: schemas.ProfileUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    name = payload.name.strip()
    if len(name) < 2:
        raise HTTPException(422, "Please enter a valid name")
    user.name = name
    user.phone = payload.phone.strip()
    user.bio = payload.bio.strip()
    user.updated_at = datetime.utcnow()
    db.commit(); db.refresh(user)
    return user

@app.patch(api + "/auth/preferences", response_model=schemas.UserOut)
def update_preferences(payload: schemas.PreferencesUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    user.theme = payload.theme
    user.updated_at = datetime.utcnow()
    db.commit(); db.refresh(user)
    return user

def normalize_photo(value: str) -> str:
    """Accept only bounded raster images, decode and re-encode to strip metadata."""
    try:
        prefix, encoded = value.split(",", 1)
        if prefix not in ("data:image/jpeg;base64", "data:image/png;base64", "data:image/webp;base64"):
            raise ValueError("Unsupported image type")
        raw = base64.b64decode(encoded, validate=True)
        if not raw or len(raw) > 2 * 1024 * 1024:
            raise ValueError("Image exceeds 2 MB")
        with Image.open(BytesIO(raw)) as source:
            if source.format not in ("JPEG", "PNG", "WEBP") or source.width * source.height > 16_000_000:
                raise ValueError("Unsupported image dimensions or format")
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((512, 512))
            output = BytesIO()
            image.save(output, format="JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode("ascii")
    except (ValueError, binascii.Error, OSError, UnidentifiedImageError, Image.DecompressionBombError):
        raise HTTPException(422, "Use a valid JPEG, PNG or WebP image up to 2 MB and 16 megapixels")

@app.post(api + "/auth/profile-photo", response_model=schemas.UserOut)
def update_photo(payload: schemas.ProfilePhotoIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    user.profile_photo = normalize_photo(payload.image)
    user.updated_at = datetime.utcnow()
    db.commit(); db.refresh(user)
    return user

@app.delete(api + "/auth/profile-photo", response_model=schemas.UserOut)
def remove_photo(db: Session = Depends(get_db), user=Depends(get_current_user)):
    user.profile_photo = None
    user.updated_at = datetime.utcnow()
    db.commit(); db.refresh(user)
    return user

@app.post(api + "/auth/change-password", response_model=schemas.TokenOut)
def change_password(payload: schemas.PasswordChange, db: Session = Depends(get_db), user=Depends(get_current_user)):
    # Lock the row and re-read it to prevent concurrent password changes.
    current = db.query(models.User).filter(models.User.id == user.id).with_for_update().populate_existing().first()
    if not current or not verify_password(payload.current_password, current.hashed_password):
        raise HTTPException(400, "Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(400, "Choose a different new password")
    current.hashed_password = hash_password(payload.new_password)
    current.token_version += 1
    current.updated_at = datetime.utcnow()
    db.commit(); db.refresh(current)
    return {"access_token": create_access_token(current.id, current.token_version), "user": current}

@app.get(api + "/dashboard/summary")
def dashboard(db: Session = Depends(get_db), user=Depends(get_current_user)):
    tx = db.query(models.Transaction).filter(models.Transaction.user_id == user.id).all()
    income = sum(t.amount for t in tx if t.kind == "income")
    expense = sum(t.amount for t in tx if t.kind == "expense")
    investments = db.query(models.Investment).filter(models.Investment.user_id == user.id).all()
    goals = db.query(models.Goal).filter(models.Goal.user_id == user.id).all()
    return {"income": income, "expenses": expense, "balance": income-expense, "savings_rate": round((income-expense)/income*100, 1) if income else 0, "transaction_count": len(tx), "investment_value": sum(i.current_value for i in investments), "goals_count": len(goals), "recent_transactions": [schemas.TransactionOut.model_validate(t).model_dump(mode="json") for t in sorted(tx, key=lambda x:x.transaction_date, reverse=True)[:5]]}

@app.get(api + "/transactions", response_model=list[schemas.TransactionOut])
def list_transactions(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.Transaction).filter(models.Transaction.user_id == user.id).order_by(models.Transaction.transaction_date.desc()).all()

def transaction_values(payload, db, user_id, exclude_id=None, auto_category=True):
    if payload.kind not in ("income", "expense"):
        raise HTTPException(400, "kind must be income or expense")
    values = payload.model_dump()
    if not values["title"].strip():
        raise HTTPException(422, "Description cannot be empty")
    values["title"] = values["title"].strip()
    if auto_category and payload.category == "Other":
        values["category"] = categorize_transaction(payload.title + " " + payload.merchant)["category"]
    query = db.query(models.Transaction).filter(models.Transaction.user_id == user_id, models.Transaction.kind == "expense")
    if exclude_id is not None:
        query = query.filter(models.Transaction.id != exclude_id)
    recent = [x.amount for x in query.order_by(models.Transaction.transaction_date.desc()).limit(30).all()]
    values["flagged"] = anomaly_check(payload.amount, recent)["is_anomaly"] if payload.kind == "expense" else False
    return values

@app.post(api + "/transactions", response_model=schemas.TransactionOut)
def add_transaction(payload: schemas.TransactionWrite, db: Session = Depends(get_db), user=Depends(get_current_user)):
    obj = models.Transaction(user_id=user.id, **transaction_values(payload, db, user.id))
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

def owned_transaction(transaction_id: int, db: Session, user_id: int):
    obj = db.query(models.Transaction).filter(models.Transaction.id == transaction_id, models.Transaction.user_id == user_id).first()
    if not obj:
        raise HTTPException(404, "Transaction not found")
    return obj

@app.put(api + "/transactions/{transaction_id}", response_model=schemas.TransactionOut)
def update_transaction(transaction_id: int, payload: schemas.TransactionWrite, db: Session = Depends(get_db), user=Depends(get_current_user)):
    obj = owned_transaction(transaction_id, db, user.id)
    for field, value in transaction_values(payload, db, user.id, exclude_id=obj.id, auto_category=False).items():
        setattr(obj, field, value)
    db.commit(); db.refresh(obj)
    return obj

@app.delete(api + "/transactions/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    obj = owned_transaction(transaction_id, db, user.id)
    db.delete(obj); db.commit()
    return Response(status_code=204)

@app.get(api + "/budgets", response_model=list[schemas.BudgetOut])
def list_budgets(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.Budget).filter(models.Budget.user_id == user.id).all()

@app.post(api + "/budgets", response_model=schemas.BudgetOut)
def add_budget(payload: schemas.BudgetIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    obj = models.Budget(user_id=user.id, **payload.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj

@app.get(api + "/goals", response_model=list[schemas.GoalOut])
def list_goals(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.Goal).filter(models.Goal.user_id == user.id).all()

@app.post(api + "/goals", response_model=schemas.GoalOut)
def add_goal(payload: schemas.GoalIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    obj = models.Goal(user_id=user.id, **payload.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj

@app.get(api + "/investments", response_model=list[schemas.InvestmentOut])
def list_investments(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.Investment).filter(models.Investment.user_id == user.id).all()

@app.post(api + "/investments", response_model=schemas.InvestmentOut)
def add_investment(payload: schemas.InvestmentIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    obj = models.Investment(user_id=user.id, **payload.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj

@app.get(api + "/analytics/overview")
def analytics(db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = db.query(models.Transaction).filter(models.Transaction.user_id == user.id).all()
    by_category = {}
    by_month = {}
    for row in rows:
        if row.kind == "expense":
            by_category[row.category] = by_category.get(row.category, 0) + row.amount
            key = row.transaction_date.strftime("%Y-%m")
            by_month[key] = by_month.get(key, 0) + row.amount
    return {"by_category": [{"category": k, "amount": round(v,2)} for k,v in by_category.items()], "by_month": [{"month": k, "amount": round(v,2)} for k,v in sorted(by_month.items())], "forecast": expense_forecast(db, user.id)}

@app.get(api + "/health-score")
def health_score(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return financial_health(db, user.id)

@app.get(api + "/notifications")
def notifications(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.Notification).filter(models.Notification.user_id == user.id).order_by(models.Notification.created_at.desc()).limit(50).all()

@app.get(api + "/learning")
def learning():
    return [
        {"id":1,"title":"Build an emergency fund","category":"Saving","level":"Beginner","duration":"8 min","description":"Understand why an emergency fund matters and how to build one gradually."},
        {"id":2,"title":"Create a practical monthly budget","category":"Budgeting","level":"Beginner","duration":"10 min","description":"Learn a simple framework for planning income, expenses and savings."},
        {"id":3,"title":"Understand investment risk","category":"Investing","level":"Intermediate","duration":"12 min","description":"Explore risk, diversification, volatility and long-term thinking."},
        {"id":4,"title":"Recognize common financial scams","category":"Safety","level":"Beginner","duration":"7 min","description":"Learn to identify phishing, impersonation and suspicious payment requests."}
    ]

@app.post(api + "/ai/chat")
async def ai_chat(payload: schemas.ChatIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    summary = dashboard(db, user)
    context = f"Income {summary['income']:.2f}; expenses {summary['expenses']:.2f}; savings balance {summary['balance']:.2f} INR; investments {summary['investment_value']:.2f} INR."
    answer = await ask_gemini(payload.message, context)
    return {"answer": answer, "provider": "gemini" if settings.gemini_api_key else "configuration_help"}

@app.get(api + "/admin/overview")
def admin_overview(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return {"users": db.query(models.User).count(), "transactions": db.query(models.Transaction).count(), "budgets": db.query(models.Budget).count(), "goals": db.query(models.Goal).count(), "note":"Aggregate platform metrics only; user financial details are not exposed."}
