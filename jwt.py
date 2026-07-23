from fastapi import FastAPI, Depends,HTTPException
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)

from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import (
    Column,
    Integer,
    String,
    select
)

from pydantic import BaseModel

from passlib.context import CryptContext

from jose import jwt,JWTError,ExpiredSignatureError

from datetime import (
    datetime,
    timedelta,
    UTC
)

# =====================================================
# FastAPI
# =====================================================

app = FastAPI()

# =====================================================
# Database Configuration
# =====================================================

DATABASE_URL = "sqlite+aiosqlite:///./jwt.db"

engine = create_async_engine(
    DATABASE_URL,
    echo=True
)

SessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False
)

# =====================================================
# Base Model
# =====================================================

class Base(DeclarativeBase):
    pass

# =====================================================
# User Model
# =====================================================

class User(Base):

    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    username = Column(
        String,
        unique=True,
        nullable=False
    )

    password = Column(
        String,
        nullable=False
    )

# =====================================================
# Database Dependency
# =====================================================

async def get_db():

    async with SessionLocal() as db:
        yield db

# =====================================================
# Create Tables
# =====================================================

@app.on_event("startup")
async def startup():

    async with engine.begin() as conn:
        await conn.run_sync(
            Base.metadata.create_all
        )

# =====================================================
# Password Hashing
# =====================================================

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

def hash_password(password: str):

    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
)->bool:

    return pwd_context.verify(
        plain_password,
        hashed_password
    )

# =====================================================
# JWT Configuration
# =====================================================

SECRET_KEY = "my-secret-key"

ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 30

# =====================================================
# Security
# =====================================================

security=HTTPBearer()

# =====================================================
# Pydantic Schemas
# =====================================================

class UserRegister(BaseModel):

    username: str

    password: str


class UserLogin(BaseModel):

    username: str

    password: str

# =====================================================
# JWT Helper Function
# =====================================================

def create_access_token(dic:dict):
    to_encode=dic.copy()
    expire=datetime.now(UTC)+timedelta(hours=1)
    to_encode["exp"]=expire
    token=jwt.encode(to_encode,SECRET_KEY,ALGORITHM)
    return token

def decode_access_token(token:str):
    try:
      decode_token=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
      return decode_token
    except ExpiredSignatureError:
        print("Token is expired")
        return None

    except JWTError:
        print("Invalid jwt")
        return None


# =====================================================
# Current User Dependency
# =====================================================
async def get_current_user(credential:HTTPAuthorizationCredentials=Depends(security),db:AsyncSession=Depends(get_db)):
    token=credential.credentials
    payload=decode_access_token(token)

    user_id=payload.get("sub")
    result=await db.execute(select(User).where(User.id==int(user_id)))
    user=result.scalars().first()

    if user is None:
        raise HTTPException("User not found")
    return user


# =====================================================
# YOUR ENDPOINTS START HERE
# =====================================================

# POST /register
@app.post("/register")
async def register(user:UserRegister,db:AsyncSession=Depends(get_db)):
    result=await select(User).where(User.username==user.username)
    existed_user=result.scalars().first()

    if existed_user is not None:
        raise HTTPException(status_code=400,detail="User already existed")

    new_user=User(username=user.username,password=hash_password(user.password))

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return {"message":"User added successfully"}
 

# POST /login
@app.post("/login")
async def Login(user:UserLogin,db:AsyncSession=Depends(get_db)):
    result=db.execute(select(User).where(User.username ==user.username))
    existed_user=result.scalars().first()
    
    if existed_user is  None:
        raise HTTPException(status_code=400,detail="User not existed")

    passed = verify_password(user.password,existed_user.password)
    if not passed:
        raise HTTPException(status_code=400,detail="password doesnt match")


    dic={
        "sub":str(existed_user.id),
        "username":existed_user.username
    }
    token=create_access_token(dic)
    return {"access_token":token,
            "token_type":"bearer"}

# GET /profile
@app.get("/profile")
async def Profile(user:User=Depends(get_current_user)):
    return{
        "id":user.id,
        "username":user.username
    }