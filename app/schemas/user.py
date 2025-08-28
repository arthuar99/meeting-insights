from pydantic import BaseModel, EmailStr
from enum import Enum

class Role(str, Enum):
    admin = "admin"
    employee = "employee"

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: Role = Role.employee

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: Role

    class Config:
        from_attributes = True
