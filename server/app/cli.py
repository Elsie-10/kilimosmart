"""Administrative command line tools for the Kilimo API."""

import getpass

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.user import User
from app.models.farmer import Farmer
from app.services.account_service import create_admin_account, create_trusted_account


def register_admin() -> int:
    """Interactively create an administrator without putting a password in shell history."""
    print("Create KilimoSmart administrator")
    email = input("Email: ").strip().lower()
    username = input("Username: ").strip()
    full_name = input("Full name: ").strip() or None
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")

    if "@" not in email or not username:
        print("A valid email and non-empty username are required.")
        return 2
    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        print("Password must be 12 or more characters and at most 72 UTF-8 bytes.")
        return 2
    if password != confirmation:
        print("Passwords do not match.")
        return 2

    db: Session = SessionLocal()
    try:
        admin = create_admin_account(db, email, username, password, full_name)
        print(f"Administrator account created for {email} (user id {admin.id}).")
        return 0
    except ValueError as exc:
        print(str(exc))
        return 2
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def register_loan_officer() -> int:
    """Provision an operational loan officer from a trusted terminal session."""
    print("Create KilimoSmart loan officer")
    email = input("Email: ").strip().lower()
    username = input("Username: ").strip()
    full_name = input("Full name: ").strip() or None
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        print("Passwords do not match.")
        return 2

    db: Session = SessionLocal()
    try:
        user = create_trusted_account(db, email, username, password, "loan_officer", full_name)
        print(f"Loan officer account created for {email} (user id {user.id}).")
        return 0
    except ValueError as exc:
        print(str(exc))
        return 2
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def link_farmer_account() -> int:
    """Link a signed-up farmer login to an onboarded farmer record."""
    email = input("Farmer account email: ").strip().lower()
    try:
        farmer_id = int(input("Farmer record ID: ").strip())
    except ValueError:
        print("Farmer record ID must be a number.")
        return 2
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
        if user is None or farmer is None:
            print("User account or farmer record was not found.")
            return 2
        if user.role != "farmer":
            print("Only farmer accounts can be linked to farmer records.")
            return 2
        if db.query(User).filter(User.farmer_id == farmer_id, User.id != user.id).first():
            print("That farmer record is already linked to another account.")
            return 2
        user.farmer_id = farmer_id
        db.commit()
        print(f"Linked {email} to farmer record {farmer_id}.")
        return 0
    finally:
        db.close()


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="KilimoSmart administration tools")
    parser.add_argument("command", choices=("create-admin", "create-loan-officer", "link-farmer"))
    args = parser.parse_args()
    if args.command == "create-admin":
        return register_admin()
    if args.command == "create-loan-officer":
        return register_loan_officer()
    if args.command == "link-farmer":
        return link_farmer_account()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
