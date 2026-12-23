from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    phone: str = ""
    bio: str = ""
    profile_photo: str | None = None
    theme: Literal["light", "dark"] = "light"
    currency: str = "INR"
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class ProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str = Field(default="", max_length=32)
    bio: str = Field(default="", max_length=500)
    model_config = ConfigDict(extra="forbid")

class PreferencesUpdate(BaseModel):
    theme: Literal["light", "dark"]
    model_config = ConfigDict(extra="forbid")

class ProfilePhotoIn(BaseModel):
    image: str = Field(min_length=20, max_length=2_800_000)
    model_config = ConfigDict(extra="forbid")

class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    model_config = ConfigDict(extra="forbid")

class TransactionIn(BaseModel):
    title: str
    amount: float = Field(gt=0)
    kind: str = "expense"
    category: str = "Other"
    merchant: str = ""
    transaction_date: date = Field(default_factory=date.today)
    note: str = ""

class TransactionWrite(TransactionIn):
    title: str = Field(min_length=1, max_length=180)
    amount: float = Field(gt=0, allow_inf_nan=False)
    kind: Literal["income", "expense"] = "expense"
    category: str = Field(default="Other", max_length=80)
    merchant: str = Field(default="", max_length=120)
    note: str = Field(default="", max_length=4000)
    model_config = ConfigDict(extra="forbid")

class TransactionOut(TransactionIn):
    id: int
    flagged: bool = False
    model_config = ConfigDict(from_attributes=True)

class BudgetIn(BaseModel):
    category: str
    limit_amount: float = Field(gt=0)
    month: str = Field(pattern=r"^\d{4}-\d{2}$")

class BudgetOut(BudgetIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class GoalIn(BaseModel):
    title: str
    target_amount: float = Field(gt=0)
    saved_amount: float = Field(default=0, ge=0)
    target_date: date | None = None

class GoalOut(GoalIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class InvestmentIn(BaseModel):
    asset_name: str
    asset_type: str
    invested_amount: float = Field(gt=0)
    current_value: float = Field(ge=0)

class InvestmentOut(InvestmentIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
