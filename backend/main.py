from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.login import router as login_router
from chat_conv import router as chat_router

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", 
                   "http://localhost:5500",
                   "https://bangboost-zzz.netlify.app" #DO NOT USE, contains older version of website frontend
                   "https://godemperorvars.github.io"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(login_router)
app.include_router(chat_router)

#cheeseburbgrer