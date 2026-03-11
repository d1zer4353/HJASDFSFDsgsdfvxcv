
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import random

from database import (
    get_balance, change_balance, get_jackpot, add_jackpot, reset_jackpot,
    get_free_spins, add_free_spins, consume_free_spin
)
from slot_engine import generate_grid, tumble_spin, count_scatters
from anti_cheat import validate_bet, try_begin_spin, finish_spin

from admin import admin

app = FastAPI()
app.include_router(admin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

JACKPOT_CONTRIBUTION = 0.01     # 1% of paid bet
JACKPOT_HIT_CHANCE = 0.0005     # 0.05%

def build_spin_result(user_id: int, bet: float, in_bonus: bool):
    base_grid = generate_grid(in_bonus)
    tumbles, total_win, total_multiplier = tumble_spin(base_grid, bet, in_bonus)

    scatters = count_scatters(base_grid)
    fs_awarded = 0
    if scatters >= 4:
        fs_awarded = 10 if not in_bonus else 5
        add_free_spins(user_id, fs_awarded)

    jackpot_before = get_jackpot()
    jackpot_hit = False
    jackpot_win = 0.0

    if not in_bonus:
        add_jackpot(round(bet * JACKPOT_CONTRIBUTION, 2))

        # progressive jackpot trigger
        if random.random() < JACKPOT_HIT_CHANCE:
            jackpot_hit = True
            jackpot_win = get_jackpot()
            reset_jackpot()

    total_win = round(total_win + jackpot_win, 2)

    if total_win > 0:
        change_balance(user_id, total_win)

    return {
        "grid": tumbles[-1]["grid"] if tumbles else base_grid,
        "tumbles": tumbles,
        "total_win": round(total_win, 2),
        "multiplier_total": total_multiplier,
        "jackpot": get_jackpot(),
        "jackpot_before": jackpot_before,
        "jackpot_hit": jackpot_hit,
        "jackpot_win": round(jackpot_win, 2),
        "balance": round(get_balance(user_id), 2),
        "free_spins": get_free_spins(user_id),
        "fs_awarded": fs_awarded,
        "scatters": scatters,
        "in_bonus": in_bonus
    }

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/spin")
def spin(user_id: int, bet: float):
    try:
        bet = validate_bet(bet)
    except ValueError as e:
        return {"error": str(e)}

    err = try_begin_spin(user_id)
    if err:
        return {"error": err}

    try:
        in_bonus = get_free_spins(user_id) > 0

        if in_bonus:
            consume_free_spin(user_id)
        else:
            balance = get_balance(user_id)
            if balance < bet:
                return {"error": "balance"}
            change_balance(user_id, -bet)

        return build_spin_result(user_id, bet, in_bonus)
    finally:
        finish_spin(user_id)

@app.get("/buy_bonus")
def buy_bonus(user_id: int, bet: float):
    try:
        bet = validate_bet(bet)
    except ValueError as e:
        return {"error": str(e)}

    err = try_begin_spin(user_id)
    if err:
        return {"error": err}

    try:
        price = round(bet * 50, 2)
        balance = get_balance(user_id)
        if balance < price:
            return {"error": "balance"}

        change_balance(user_id, -price)
        add_free_spins(user_id, 10)

        return {
            "ok": True,
            "message": "bonus_bought",
            "free_spins": get_free_spins(user_id),
            "balance": round(get_balance(user_id), 2),
            "jackpot": get_jackpot()
        }
    finally:
        finish_spin(user_id)

@app.get("/jackpot")
def jackpot():
    return {
        "jackpot": get_jackpot(),
        "contribution_percent": JACKPOT_CONTRIBUTION * 100,
        "chance_percent": JACKPOT_HIT_CHANCE * 100
    }
