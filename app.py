from fastapi import FastAPI,Response,Request,Depends,HTTPException
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker,AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column,String,Integer
from sqlalchemy import select
from passlib.context import CryptContext
from pydantic import BaseModel
import secrets

DATABASE_URL="sqlite+aiosqlite:///./session.db"
engine=create_async_engine(DATABASE_URL,echo=True)

sessionLocal=async_sessionmaker(bind=engine,expire_on_commit=False)

class Base(DeclarativeBase):
    pass

app=FastAPI()
async def get_db():
   async with sessionLocal() as db:
       yield db

class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True)
    username=Column(String)
    password=Column(String)


async def create_tables():
    async with engine.begin()  as conn:
        await conn.run_sync(Base.metadata.create_all)

# FIXED: FastAPI will automatically create tables when the server starts
@app.on_event("startup")
async def startup():
    await create_tables()

pwd_context=CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)
def hash_password(password:str)->str:
    return pwd_context.hash(password)

def verify_password(plain_password:str,hash_password:str)->bool:
    return pwd_context.verify(plain_password,hash_password)


class UserRegister(BaseModel):
    username:str
    password:str


class UserLogin(BaseModel):
    username:str
    password:str


sessions={}

#Register endpoint 
@app.post("/register")
async def register(user:UserRegister,db:AsyncSession=Depends(get_db)):
    result=await db.execute(select(User).where(User.username==user.username))
    existed_user=result.scalars().first()

    if existed_user is not None:
        raise HTTPException(status_code=400,detail="User already registerd")
    
    new_user=User(username=user.username,password=hash_password(user.password))
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)


    return {"message":"User registered!!!!"}

#Login endpoint
@app.post("/login")
async def Login(user:UserLogin,response:Response,db:AsyncSession=Depends(get_db)):
    result=await db.execute(select(User).where(User.username==user.username))
    existed_user=result.scalars().first()

    if existed_user is None:
        raise HTTPException(status_code=404,detail="User Not found")
    
    if not verify_password(user.password,existed_user.password):
        raise HTTPException(status_code=400,detail="Invalid password")
    
    session_id=secrets.token_hex(16)
    sessions[session_id]=existed_user.id
    response.set_cookie(key="session_id",value=session_id,httponly=True,secure=False)

    return {"message":"Login User"}
    

#Profile
@app.get("/profile")
async def profile(request:Request,db:AsyncSession=Depends(get_db)):
    session_id=request.cookies.get("session_id")
    if session_id is None:
        raise HTTPException(status_code=404,detail="User Not found")
    
    user_id=sessions.get(session_id)
    if user_id is None:
        raise HTTPException(status_code=404,detail="User Not found")
    
    result=await db.execute(select(User).where(User.id==user_id))
    user=result.scalars().first()

    if user is None:
        raise HTTPException(status_code=404,detail="User Not found")
    
    return {
        "id":user_id,
        "username":user.username
    }

@app.post("/logout")
async def logout(request:Request,response:Response):
    session_id=request.cookies.get("session_id")
    if session_id in sessions:
        del sessions[session_id]

    
    response.delete_cookie("session_id")
    return {
        "message":"Logout successfully"
    }


    

    
    




