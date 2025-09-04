import pandas as pd
import os
from fastapi import HTTPException
from datetime import datetime

CSV_FILE = "Data.csv"
LOG_FILE = "activity.log"


# ---------------- Utility Functions ----------------
def read_users():
    """Load users into a DataFrame, create file if missing."""
    if not os.path.exists(CSV_FILE):
        df = pd.DataFrame(columns=["ID", "Name", "Password", "Designation"])
        df.to_csv(CSV_FILE, index=False)
    return pd.read_csv(CSV_FILE, dtype=str)  # 👈 read all as string


def write_user(user):
    """Add a new user with a user-provided string ID (must be unique)."""
    df = read_users()

    # Check if ID already exists
    if user["ID"] in df["ID"].values:
        raise HTTPException(status_code=400, detail="Employee ID already exists")

    # Check if Name already exists (optional)
    if user["Name"] in df["Name"].values:
        raise HTTPException(status_code=400, detail="User with this Name already exists")

    # Append new row
    new_user = pd.DataFrame([{
        "ID": str(user["ID"]),
        "Name": user["Name"],
        "Password": user["Password"],
        "Designation": user["Designation"]
    }])
    df = pd.concat([df, new_user], ignore_index=True)
    df.to_csv(CSV_FILE, index=False)


def delete_user_by_id(user_id: str):
    """Delete a user by ID (string)."""
    df = read_users()
    if user_id not in df["ID"].values:
        raise HTTPException(status_code=404, detail="User not found")

    df = df[df["ID"] != user_id]
    df.to_csv(CSV_FILE, index=False)


def log_action(user: str, action: str):
    """Write action logs."""
    with open(LOG_FILE, "a") as f:
        f.write(f"{datetime.now()} - {user} - {action}\n")


def authenticate_user(user_id: str, password: str):
    """Check if user exists and password matches using ID."""
    df = read_users()
    user = df[(df["ID"].astype(str) == str(user_id)) & (df["Password"] == password)]
    if not user.empty:
        return user.iloc[0].to_dict()
    return None


def is_admin(user):
    return user["Designation"].strip().lower() == "admin"

SESSION_FILE = "sessions.csv"


def read_sessions():
    """Load active sessions."""
    if not os.path.exists(SESSION_FILE):
        df = pd.DataFrame(columns=["ID", "LoginTime"])
        df.to_csv(SESSION_FILE, index=False)
    return pd.read_csv(SESSION_FILE, dtype=str)


def write_session(user_id: str):
    """Add a session if not already logged in."""
    df = read_sessions()
    if user_id in df["ID"].values:
        raise HTTPException(status_code=400, detail="User already logged in")

    new_session = pd.DataFrame([{"ID": user_id, "LoginTime": str(datetime.now())}])
    df = pd.concat([df, new_session], ignore_index=True)
    df.to_csv(SESSION_FILE, index=False)


def delete_session(user_id: str):
    """Remove a session if it exists."""
    df = read_sessions()
    if user_id not in df["ID"].values:
        raise HTTPException(status_code=400, detail="User is not logged in")

    df = df[df["ID"] != user_id]
    df.to_csv(SESSION_FILE, index=False)


