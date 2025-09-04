from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from auth import (write_user, authenticate_user, log_action, delete_user_by_id, is_admin, 
                  read_users, delete_session, write_session)

app = FastAPI()
security = HTTPBasic()


# ---------------- Dependency ----------------
def get_current_user(credentials: HTTPBasicCredentials = Depends(security)):
    """
    Authenticate using Employee ID (instead of username) + Password.
    """
    user_id = credentials.username  # Here, username field = Employee ID
    password = credentials.password

    user = authenticate_user(user_id, password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid Employee ID or Password")
    return user


# ---------------- Endpoints ----------------
@app.post("/signup")
def signup(id: str, name: str, password: str, designation: str):
    """Register a new user with string ID provided by employee."""
    write_user({"ID": id, "Name": name, "Password": password, "Designation": designation})
    log_action(name, f"Signed up with ID {id}")
    return {"message": f"User {name} registered successfully with ID {id}"}


# @app.post("/login")
# def login(current_user: dict = Depends(get_current_user)):
#     """Employee/Admin login using ID + Password."""
#     write_session(current_user["ID"])  # prevent multiple logins
#     log_action(current_user["Name"], f"Logged in with ID {current_user['ID']}")
#     return {"message": f"Hi {current_user['Name']}, Welcome to SBI."}

from fastapi import Body

@app.post("/login")
def login(id: str = Body(...), password: str = Body(...)):
    """Employee/Admin login using ID + Password from body."""
    user = authenticate_user(id, password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid Employee ID or Password")

    write_session(user["ID"])  # prevent multiple logins
    log_action(user["Name"], f"Logged in with ID {user['ID']}")
    return {"message": f"Hi {user['Name']}, Welcome to SBI."}



@app.post("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    """Log out the current user."""
    delete_session(current_user["ID"])  # remove session
    log_action(current_user["Name"], f"Logged out (ID {current_user['ID']})")
    return {"message": f"User {current_user['ID']} logged out successfully"}


@app.delete("/delete_self")
def delete_self(current_user: dict = Depends(get_current_user)):
    """Allow employee to delete their own account by string ID."""
    user_id = current_user["ID"]
    delete_user_by_id(user_id)
    log_action(current_user["Name"], f"Deleted own account (ID {user_id})")
    return {"message": f"User ID {user_id} deleted successfully"}


@app.delete("/delete_user/{user_id}")
def delete_user_admin(user_id: str, current_user: dict = Depends(get_current_user)):
    """Allow admin to delete another account by ID."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Only admin can delete other accounts")

    if current_user["ID"] == user_id:
        raise HTTPException(status_code=400, detail="Admin cannot delete own account via this endpoint")

    delete_user_by_id(user_id)
    log_action(current_user["Name"], f"Deleted user ID {user_id}")
    return {"message": f"User ID {user_id} deleted by admin"}


@app.get("/logs")
def get_logs(current_user: dict = Depends(get_current_user)):
    """Allow admin to view logs."""
    print(current_user["Name"])
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Only admin can view logs")

    try:
        with open("activity.log", "r") as f:
            return {"logs": f.readlines()}
    except FileNotFoundError:
        return {"logs": []}


@app.get("/users")
def list_users(current_user: dict = Depends(get_current_user)):
    """Allow admin to list all users (for management)."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Only admin can view user list")

    df = read_users()
    return {"users": df.to_dict(orient="records")}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
