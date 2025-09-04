from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import pandas as pd
import uuid
import logging

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# --- CSV File and Log Setup --- 
USER_FILE = "Data.csv"
LOG_FILE = "activity.log"

# Configure Logging
logging.basicConfig(filename=LOG_FILE, level=logging.INFO, format="%(asctime)s - %(message)s")

# Active sessions {user_id: session_token}
active_sessions = {}

# Root URL -> login page
@app.get("/", response_class=HTMLResponse)
def root():
    return FileResponse("templates/login.html")

# Serve static HTML
@app.get("/signup-page")
def signup_page():
    return FileResponse("templates/signup.html")

@app.get("/login-page")
def login_page():
    return FileResponse("templates/login.html")


# --- Helper Functions ---
def load_users():
    try:
        return pd.read_csv(USER_FILE)
    except FileNotFoundError:
        df = pd.DataFrame(columns=["ID", "Name", "Password", "Designation"])
        df.to_csv(USER_FILE, index=False)
        return df

def save_users(df):
    df.to_csv(USER_FILE, index=False)

def log_activity(user_id, activity):
    logging.info(f"User {user_id}: {activity}")

# --- Routes ---
@app.post("/signup")
def signup(id: str, name: str, password: str, designation: str):
    df = load_users()
    if id in df["ID"].astype(str).values:
        raise HTTPException(status_code=400, detail="User ID already exists")

    new_user = {"ID": id, "Name": name, "Password": password, "Designation": designation}
    df = pd.concat([df, pd.DataFrame([new_user])], ignore_index=True)
    save_users(df)
    log_activity(id, "Signed up")
    return {"message": "Signup successful!"}

@app.post("/login")
def login(id: str, password: str):
    df = load_users()
    user = df[(df["ID"].astype(str) == id) & (df["Password"] == password)]

    if user.empty:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if id in active_sessions:
        raise HTTPException(status_code=403, detail="User already logged in")

    session_token = str(uuid.uuid4())
    active_sessions[id] = session_token
    log_activity(id, "Logged in")

    return RedirectResponse(url=f"/welcome/{id}", status_code=303)

@app.get("/welcome/{id}", response_class=HTMLResponse)
def welcome(request: Request, id: str):
    df = load_users()
    user = df[df["ID"].astype(str) == id]

    if user.empty or id not in active_sessions:
        raise HTTPException(status_code=401, detail="Unauthorized")

    name = user.iloc[0]["Name"]
    designation = user.iloc[0]["Designation"].lower()

    return templates.TemplateResponse(
        "welcome.html",
        {"request": request, "id": id, "name": name, "designation": designation}
    )


# @app.get("/welcome/{id}", response_class=HTMLResponse)
# def welcome(id: str):
#     df = load_users()
#     user = df[df["ID"].astype(str) == id]

#     if user.empty or id not in active_sessions:
#         raise HTTPException(status_code=401, detail="Unauthorized")

#     name = user.iloc[0]["Name"]
#     return f"<h1>Hi {name}, Welcome to SBI.</h1>"

@app.post("/logout")
def logout(id: str):
    if id not in active_sessions:
        raise HTTPException(status_code=400, detail="User not logged in")

    active_sessions.pop(id)
    log_activity(id, "Logged out")
    return {"message": "Logout successful"}

@app.post("/change-password")
def change_password(id: str, old_password: str, new_password: str):
    df = load_users()
    user_idx = df.index[(df["ID"].astype(str) == id) & (df["Password"] == old_password)].tolist()

    if not user_idx:
        raise HTTPException(status_code=401, detail="Incorrect ID or Password. Try again.")

    idx = user_idx[0]
    df.at[idx, "Password"] = new_password
    save_users(df)
    log_activity(id, "Changed password")
    return {"message": "Password changed successfully"}


@app.get("/logs", response_class=HTMLResponse)
def get_logs(request: Request, id: str):
    df = load_users()
    user = df[df["ID"].astype(str) == id]

    # Must be logged in
    if user.empty or id not in active_sessions:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Must be admin
    if user.iloc[0]["Designation"].lower() != "admin":
        raise HTTPException(status_code=403, detail="Access denied")

    # Read logs
    with open(LOG_FILE, "r") as f:
        logs = f.readlines()

    return templates.TemplateResponse(
        "logs.html",
        {"request": request, "logs": logs}
    )


# @app.get("/logs")
# def get_logs(id: str):
#     df = load_users()
#     user = df[df["ID"].astype(str) == id]

#     # Must be logged in
#     if user.empty or id not in active_sessions:
#         raise HTTPException(status_code=401, detail="Unauthorized")

#     # Must be admin
#     if user.iloc[0]["Designation"].lower() != "admin":
#         raise HTTPException(status_code=403, detail="Access denied")

#     # Read logs
#     with open(LOG_FILE, "r") as f:
#         logs = f.readlines()

#     return {"logs": logs}


# @app.get("/logs")
# def get_logs(id: str, password: str):
#     df = load_users()
#     user = df[(df["ID"].astype(str) == id) & (df["Password"] == password)]

#     if user.empty or user.iloc[0]["Designation"].lower() != "admin":
#         raise HTTPException(status_code=403, detail="Access denied")

#     with open(LOG_FILE, "r") as f:
#         logs = f.readlines()
#     return {"logs": logs}


@app.get("/change-password-page", response_class=HTMLResponse)
def change_password_page():
    return FileResponse("templates/change_password.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
