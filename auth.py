"""Auth helpers — signup, login, trial management."""
from datetime import datetime, timedelta
import bcrypt
from database import SessionLocal, User, init_db
from config import TRIAL_DAYS


def hash_pw(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()

def verify_pw(pw: str, hashed: str) -> bool:
    return bcrypt.checkpw(pw.encode(), hashed.encode())


def signup(email: str, password: str, full_name: str,
           company_name: str) -> tuple[bool, str]:
    """
    Create a new founder account.
    Returns (success: bool, message: str).
    """
    init_db()
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email.lower()).first():
            return False, "An account with that email already exists."
        if len(password) < 8:
            return False, "Password must be at least 8 characters."
        if not company_name.strip():
            return False, "Company name is required."

        user = User(
            email=email.lower().strip(),
            password_hash=hash_pw(password),
            full_name=full_name.strip(),
            company_name=company_name.strip(),
            trial_start=datetime.utcnow(),
            trial_active=True,
        )
        db.add(user)
        db.commit()
        return True, "Account created successfully."
    except Exception as e:
        return False, f"Signup error: {e}"
    finally:
        db.close()


def login(email: str, password: str) -> dict | None:
    """Returns user dict if valid, None otherwise."""
    db = SessionLocal()
    try:
        u = db.query(User).filter(
            User.email == email.lower().strip(),
            User.is_active == True,
        ).first()
        if not u or not verify_pw(password, u.password_hash):
            return None
        u.last_login = datetime.utcnow()
        db.commit()
        return _to_dict(u)
    finally:
        db.close()


def get_user(user_id: int) -> dict | None:
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.id == user_id).first()
        return _to_dict(u) if u else None
    finally:
        db.close()


def trial_days_left(user_dict: dict) -> int:
    trial_start = user_dict.get("trial_start")
    if not trial_start:
        return 0
    expires = trial_start + timedelta(days=TRIAL_DAYS)
    delta = expires - datetime.utcnow()
    return max(0, delta.days)


def is_trial_active(user_dict: dict) -> bool:
    return trial_days_left(user_dict) > 0


def change_password(user_id: int, old_pw: str, new_pw: str) -> tuple[bool, str]:
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.id == user_id).first()
        if not u or not verify_pw(old_pw, u.password_hash):
            return False, "Current password is incorrect."
        if len(new_pw) < 8:
            return False, "New password must be at least 8 characters."
        u.password_hash = hash_pw(new_pw)
        db.commit()
        return True, "Password updated."
    finally:
        db.close()


def update_notifications(user_id: int, email_alerts: bool, daily_digest: bool):
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.id == user_id).first()
        if u:
            u.email_alerts = email_alerts
            u.daily_digest = daily_digest
            db.commit()
    finally:
        db.close()


def ensure_admin():
    """Create a superadmin account for you to manage all users."""
    init_db()
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.role == "admin").first():
            db.add(User(
                email="admin@neurochain.ai",
                password_hash=hash_pw("neurochain-admin-2024"),
                full_name="NeuroChain Admin",
                company_name="NeuroChain",
                role="admin",
                trial_active=False,   # admin never expires
            ))
            db.commit()
    finally:
        db.close()


def _to_dict(u: User) -> dict:
    return {
        "id":           u.id,
        "email":        u.email,
        "full_name":    u.full_name,
        "company_name": u.company_name,
        "role":         u.role,
        "trial_start":  u.trial_start,
        "trial_active": u.trial_active,
        "email_alerts": u.email_alerts,
        "daily_digest": u.daily_digest,
        "created_at":   u.created_at,
    }
