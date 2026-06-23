from db import MongoDB
from auth import hash_password
import getpass

db = MongoDB()

# =========================
# CREATE USER FUNCTION
# =========================
def create_user():
    print("\n=== CREATE NEW USER ===\n")

    username = input("Username: ")
    password = getpass.getpass("Password: ")
    role = input("Role (admin / engineer / viewer): ")

    if role not in ["admin", "engineer", "viewer"]:
        print("Invalid role! Defaulting to viewer.")
        role = "viewer"

    # check if user exists
    existing = db.find_one("users", {"username": username})
    if existing:
        print("User already exists!")
        return

    # hash password
    hashed_pw = hash_password(password)

    user_data = {
        "username": username,
        "password": hashed_pw,
        "role": role,
        "created_at": db.utcnow() if hasattr(db, "utcnow") else None
    }

    db.insert("users", user_data)

    print(f"\nUser '{username}' created successfully with role '{role}'")


# =========================
# RUN SCRIPT
# =========================
if __name__ == "__main__":
    create_user()