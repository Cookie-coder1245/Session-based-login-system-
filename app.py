#*************************#
# Session practice        #
#*************************#

from fastapi import FastAPI,Request,Response
from starlette.middleware.sessions import SessionMiddleware

app=FastAPI()

app.add_middleware(
    SessionMiddleware,
    secret_key="my-secret-key"
)

@app.post("/student")
async def post_std(name:str,request:Request):
    request.session["name"]=name
    return {
        "message":"User added "
    }

@app.get("/student")
async def get_std(request:Request):
   name=request.session.get("name")
   return {
        "message":"Here users ",
        "name":name
    }

@app.post("/student/detail")
async def details(name:str,subject:str,request:Request):
    request.session["name"]=name
    request.session["subject"]=subject

    return {"message":"User detail added"}


@app.post("/student/visit")
async def visit(request:Request):
    count = request.session.get("count", 0)
    request.session["count"]=count+1
    return {
        "message":"Visit increase "
    }


@app.patch("/student/subjectupdate")
async def visit(subject:str,request:Request):
    request.session["subject"]=subject
    return {
        "message":"Subject updated "
    }


@app.delete("/student/")
async def visit(request:Request):
    request.session.clear()
    return {
        "message":"Session cleared "
    }

    
#delete one student
@app.delete("/student/delete")
async def delete_subject(request:Request):
    request.session.pop("subject",None)
    return {"message":"session deleted"}
    

@app.get("/session")
async def get_session(request:Request):
    return dict(request.session)


#*************************#
# Cookie practice         #
#*************************#

@app.post("/set-cookie")
async def set_cookie(username:str,response:Response):
    response.set_cookie(key="username",value=username,secure=False,httponly=True,max_age=36000)
    return {"message":"Cookie created"}

@app.get("/get-cookie")
async def get_cookie(request:Request):
    username=request.cookies.get("username")
    
    return {"message":"Cookie created",
            "Username":username}

@app.post("/setCookies")
async def set_cookie(username:str,theme:str,language:str,response:Response):
    response.set_cookie(key="username",value=username,secure=False,httponly=True,max_age=36000)
    response.set_cookie(key="theme",value=theme,secure=False,httponly=True,max_age=36000)
    response.set_cookie(key="language",value=language,secure=False,httponly=True,max_age=36000)
    return {"message":"Cookie created"}

@app.get("/get-cookie")
async def get_cookie(request:Request):
    username=request.cookies.get("username")
    theme=request.cookies.get("theme")
    language=request.cookies.get("language")
    
    return {"message":"Cookie created",
            "Username":username,
            "language":language,
             "theme":theme}

@app.patch("/update_cookie")
async def update_theme(theme:str,response:Response):
    response.set_cookie(key="theme",value=theme,httponly=True,max_age=36000)
    return {"message":"cookie updated"}

@app.delete("/delete_cookie")
async def delete_theme(theme:str,response:Response):
    response.delete_cookie("theme")
    return {"message":"cookie deleted"}

@app.delete("/deleteCookies")
async def delete_all(response:Response):
    response.delete_cookie("theme")
    response.delete_cookie("username")
    response.delete_cookie("language")
    return {"message":"cookie deleted"}










