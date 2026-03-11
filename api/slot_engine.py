
import random
from collections import Counter

# Symbols
LOW = ["🍉", "🍓", "🍇", "🍌", "🍎"]
PREMIUM = ["💎"]
WILD = "🍭"
SCATTER = "⭐"

# Sweet-style multiplier bombs
MULTIPLIER_BOMBS = [2, 5, 10, 25, 50]

# Reel strips (weighted, not pure random grid)
# Each column pulls symbols from its own strip.
REEL_STRIPS = [
    ["🍉","🍓","🍇","🍌","🍎","🍉","🍓","💎","🍇","🍌","🍎","🍉","🍭","🍇","🍓","🍌","🍎","⭐","🍉","🍓","🍇","🍌","💎","🍎"],
    ["🍇","🍌","🍎","🍉","🍓","🍇","💎","🍌","🍎","🍉","🍓","🍭","🍇","🍌","🍎","🍉","⭐","🍓","🍇","💎","🍌","🍎","🍉","🍓"],
    ["🍌","🍎","🍉","🍓","🍇","🍌","🍎","💎","🍉","🍓","🍇","🍌","🍭","🍎","🍉","🍓","⭐","🍇","🍌","💎","🍎","🍉","🍓","🍇"],
    ["🍎","🍉","🍓","🍇","🍌","🍎","🍉","💎","🍓","🍇","🍌","🍎","🍭","🍉","🍓","🍇","⭐","🍌","🍎","💎","🍉","🍓","🍇","🍌"],
    ["🍉","🍓","🍇","🍌","🍎","💎","🍉","🍓","🍇","🍌","🍎","🍭","🍉","🍓","⭐","🍇","🍌","🍎","💎","🍉","🍓","🍇","🍌","🍎"],
    ["🍓","🍇","🍌","🍎","🍉","🍓","💎","🍇","🍌","🍎","🍉","🍭","🍓","🍇","🍌","⭐","🍎","🍉","💎","🍓","🍇","🍌","🍎","🍉"],
]

# Base payouts per symbol for 8+ cluster
SYMBOL_PAYS = {
    "🍉": 0.50,
    "🍓": 0.60,
    "🍇": 0.70,
    "🍌": 0.80,
    "🍎": 1.00,
    "💎": 1.50,
}

def make_reel_state():
    """
    Tracks current stop index per reel so refills come from the strip naturally.
    """
    return [random.randint(0, len(strip) - 1) for strip in REEL_STRIPS]

def take_from_strip(reel_index: int, stop_index: int, count: int = 5):
    strip = REEL_STRIPS[reel_index]
    out = []
    idx = stop_index
    for _ in range(count):
        out.append(strip[idx % len(strip)])
        idx += 1
    return out, idx % len(strip)

def generate_grid(in_bonus: bool = False):
    """
    Builds a 5x6 grid from reel strips.
    Grid format: grid[row][col]
    """
    reel_state = make_reel_state()
    cols = []

    for reel_index in range(6):
        column, next_idx = take_from_strip(reel_index, reel_state[reel_index], 5)

        # Bonus mode: slightly improve reel quality by rare upgrades
        if in_bonus:
            for i, sym in enumerate(column):
                r = random.random()
                if sym in LOW and r < 0.04:
                    column[i] = "💎"
                elif r < 0.02:
                    column[i] = "🍭"

        cols.append(column)
        reel_state[reel_index] = next_idx

    grid = [[cols[c][r] for c in range(6)] for r in range(5)]
    return grid, reel_state

def count_scatters(grid):
    return sum(1 for row in grid for sym in row if sym == SCATTER)

def _effective_counts_and_coords(grid):
    """
    Wild substitutes the best paying non-scatter symbol currently present.
    Returns:
      counts: effective cluster counts with wilds merged
      coords: coordinates belonging to that effective symbol
    """
    raw_counts = Counter()
    coords = {}

    for y, row in enumerate(grid):
        for x, sym in enumerate(row):
            raw_counts[sym] += 1
            coords.setdefault(sym, []).append((y, x))

    wild_count = raw_counts.get(WILD, 0)
    low_and_premium = {k: v for k, v in raw_counts.items() if k in SYMBOL_PAYS}

    if not low_and_premium:
        return raw_counts, coords

    # Best symbol = highest payout, tie-break highest count
    best_symbol = sorted(
        low_and_premium.keys(),
        key=lambda s: (SYMBOL_PAYS[s], low_and_premium[s]),
        reverse=True
    )[0]

    counts = dict(raw_counts)
    coords_eff = {k: list(v) for k, v in coords.items()}

    if wild_count > 0:
        counts[best_symbol] = counts.get(best_symbol, 0) + wild_count
        coords_eff.setdefault(best_symbol, [])
        coords_eff[best_symbol].extend(coords.get(WILD, []))

    return counts, coords_eff

def cluster_wins(grid):
    counts, coords = _effective_counts_and_coords(grid)

    winning = []
    total_units = 0.0

    for sym, pay in SYMBOL_PAYS.items():
        count = counts.get(sym, 0)
        if count >= 8:
            total_units += count * pay
            winning.extend(coords.get(sym, []))

    # de-duplicate cells if wild got merged
    winning = list({(y, x) for y, x in winning})
    return round(total_units, 2), winning

def _next_symbol_from_reel(reel_index: int, reel_state):
    strip = REEL_STRIPS[reel_index]
    idx = reel_state[reel_index]
    sym = strip[idx % len(strip)]
    reel_state[reel_index] = (idx + 1) % len(strip)
    return sym

def apply_tumble(grid, winning, reel_state, in_bonus=False):
    """
    Removes winning symbols, collapses columns downward, refills from reel strips.
    """
    g = [row[:] for row in grid]
    win_set = set(winning)

    for y, x in win_set:
        g[y][x] = None

    rows = len(g)
    cols = len(g[0])

    for x in range(cols):
        col = [g[y][x] for y in range(rows) if g[y][x] is not None]

        while len(col) < rows:
            sym = _next_symbol_from_reel(x, reel_state)

            # Bonus mode: light premium/wild upgrades on refill
            if in_bonus:
                r = random.random()
                if sym in LOW and r < 0.04:
                    sym = "💎"
                elif r < 0.02:
                    sym = "🍭"

            col.insert(0, sym)

        for y in range(rows):
            g[y][x] = col[y]

    return g, reel_state

def roll_multiplier_bombs(in_bonus=False):
    bombs = []
    # In bonus mode, bombs appear more often
    p1 = 0.38 if not in_bonus else 0.56
    p2 = 0.18 if not in_bonus else 0.34
    p3 = 0.00 if not in_bonus else 0.10

    if random.random() < p1:
        bombs.append(random.choice(MULTIPLIER_BOMBS))
    if random.random() < p2:
        bombs.append(random.choice(MULTIPLIER_BOMBS))
    if random.random() < p3:
        bombs.append(random.choice(MULTIPLIER_BOMBS))

    return bombs

def tumble_spin(grid, bet, in_bonus=False):
    """
    Real tumble cycle:
    - evaluate current grid
    - remove winning symbols
    - drop remaining symbols
    - refill from reel strips
    - repeat
    """
    # Start reel state fresh per spin; could be passed from generate_grid if needed
    _, reel_state = generate_grid(in_bonus=False)
    current = [row[:] for row in grid]

    tumbles = []
    total_win = 0.0
    total_multiplier = 0

    max_cascades = 10 if in_bonus else 7

    for _ in range(max_cascades):
        base_units, winning = cluster_wins(current)

        if not winning:
            if not tumbles:
                tumbles.append({
                    "grid": current,
                    "winning": [],
                    "win": 0,
                    "multiplier_bombs": [],
                    "multiplier_add": 0,
                    "multiplier_total": total_multiplier
                })
            break

        bombs = roll_multiplier_bombs(in_bonus)
        mult_add = sum(bombs)
        total_multiplier += mult_add

        applied_multiplier = max(1, 1 + total_multiplier)
        tumble_win = round(base_units * bet * applied_multiplier, 2)
        total_win += tumble_win

        tumbles.append({
            "grid": [row[:] for row in current],
            "winning": [[y, x] for y, x in winning],
            "win": tumble_win,
            "multiplier_bombs": bombs,
            "multiplier_add": mult_add,
            "multiplier_total": total_multiplier
        })

        current, reel_state = apply_tumble(current, winning, reel_state, in_bonus)

    if tumbles and tumbles[-1]["winning"]:
        tumbles.append({
            "grid": current,
            "winning": [],
            "win": 0,
            "multiplier_bombs": [],
            "multiplier_add": 0,
            "multiplier_total": total_multiplier
        })

    return tumbles, round(total_win, 2), total_multiplier
