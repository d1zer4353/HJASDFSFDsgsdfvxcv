import time
import threading
from typing import Dict

MIN_BET = 0.20
MAX_BET = 100.00
SPIN_COOLDOWN = 0.45

_last_spin_at: Dict[int, float] = {}
_active_spins = set()
_lock = threading.Lock()

def validate_bet(raw_bet) -> float:
    try:
        bet = round(float(raw_bet), 2)
    except Exception:
        raise ValueError("invalid_bet")
    if bet < MIN_BET:
        raise ValueError("bet_too_low")
    if bet > MAX_BET:
        raise ValueError("bet_too_high")
    return bet

def try_begin_spin(user_id: int):
    now = time.time()
    with _lock:
        if now - _last_spin_at.get(user_id, 0.0) < SPIN_COOLDOWN:
            return "too_fast"
        if user_id in _active_spins:
            return "spin_in_progress"
        _last_spin_at[user_id] = now
        _active_spins.add(user_id)
        return None

def finish_spin(user_id: int):
    with _lock:
        _active_spins.discard(user_id)
