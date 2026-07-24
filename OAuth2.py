from fastapi import FastAPI,HTTPException
from fastapi.responses import RedirectResponse
import httpx
app = FastAPI()

from dotenv import load_dotenv
import os

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
AUTH_URL = os.getenv("AUTH_URL")
TOKEN_URL = os.getenv("TOKEN_URL")
USERINFO_URL = os.getenv("USERINFO_URL")
REDIRECT_URI = os.getenv("REDIRECT_URI")

@app.get("/login/google")
async def Login():
    url = (
    f"{AUTH_URL}"
    f"?client_id={CLIENT_ID}"
    f"&redirect_uri={REDIRECT_URI}"
    f"&response_type=code"
    f"&scope=openid%20email%20profile"
    f"&access_type=offline"
    f"&prompt=consent"     
)

    return RedirectResponse(url)


@app.get("/auth/google/callback")
async def google_callback(code:str):
    async with httpx.AsyncClient() as client:
        response =await client.post(
            TOKEN_URL,data={
        "code": code,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code"
            }
        )

    if response.status_code !=200:
        raise HTTPException(status_code=400,detail="Could not get access Token")
    token_data=response.json()

    access_token=token_data["access_token"]
    
    # Google may return this only the first time
    refresh_token = token_data.get("refresh_token")

    async with httpx.AsyncClient() as client:

        user_response=await client.get(
            USERINFO_URL,headers={
                "Authorization":f"Bearer {access_token}"
            }
        )

    if user_response.status_code != 200:
        raise HTTPException(
        status_code=400,
        detail="Could not fetch user information"
    )

    user_info=user_response.json()

    email=user_info["email"]
    name=user_info["name"]

    print(email)
    print(name)

# Find user
"""result = await db.execute(
    select(User).where(User.email == email)
)

user = result.scalars().first()

# Create user if needed

if user is None:

    user = User(
        email=email,
        username=user_info["name"]
        google_refresh_token=refresh_token
    )
else:
    # Update refresh token if Google returned a new one
    if refresh_token:
        user.google_refresh_token = refresh_token

    db.add(user)

    await db.commit()

    await db.refresh(user)

# Generate JWT

payload = {
    "sub": str(user.id),
    "email": user.email
}

token = create_access_token(payload)


return {
    "access_token": token,
    "token_type": "bearer"
}
"""

async def refresh_access_token(refresh_token: str):

    async with httpx.AsyncClient() as client:

        response = await client.post(
            TOKEN_URL,
            data={
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token"
            }
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=400,
            detail="Could not refresh access token"
        )

    token_data = response.json()

    return token_data


REVOKE_URL = "https://oauth2.googleapis.com/revoke"

@app.post("/logout")
async def logout(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):

    # ------------------------------------------
    # Find Current User
    # ------------------------------------------

    result = await db.execute(
        select(User).where(User.id == current_user.id)
    )

    user = result.scalars().first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # ------------------------------------------
    # Read Refresh Token
    # ------------------------------------------

    refresh_token = user.google_refresh_token

    if refresh_token is None:
        raise HTTPException(
            status_code=400,
            detail="No Google Refresh Token Found"
        )

    # ------------------------------------------
    # Revoke Token from Google
    # ------------------------------------------

    async with httpx.AsyncClient() as client:

        response = await client.post(
            REVOKE_URL,
            params={
                "token": refresh_token
            }
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=400,
            detail="Could not revoke Google token"
        )

    # ------------------------------------------
    # Delete Tokens from Database
    # ------------------------------------------

    user.google_access_token = None
    user.google_refresh_token = None

    await db.commit()

    # ------------------------------------------
    # Success
    # ------------------------------------------

    return {
        "message": "Logged out successfully"
    }