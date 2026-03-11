from fastapi import APIRouter
from database import get_profile, get_balance, change_balance

admin = APIRouter()

@admin.post("/admin/add_balance")
def add_balance(user_id: int, amount: float):
    change_balance(user_id, amount)
    return {"ok": True, "balance": get_balance(user_id)}

@admin.get("/admin/profile")
def profile(user_id: int):
    return get_profile(user_id)

@admin.get("/admin/stats")
def stats():
    p = get_profile(1)
    return {"message": "basic admin online", "example_profile": p}
