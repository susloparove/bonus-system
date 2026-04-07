from pydantic import BaseModel, Field


# --- AUTH ---
class LoginSchema(BaseModel):
    phone: str = Field(..., example="7777")
    password: str = Field(..., example="7777")


# --- CLIENT ---
class ClientCreate(BaseModel):
    phone: str
    name: str


# --- BONUS ---
class BonusAccrual(BaseModel):
    phone: str
    amount: int
    bonus_amount: int


class BonusWriteoff(BaseModel):
    phone: str
    bonus_amount: int


# --- RESPONSE ---
class BonusResponse(BaseModel):
    balance: int


class MessageResponse(BaseModel):
    status: str