import secrets
import random

# --- SLOTS ---
REELS = [
    ['🍒','🍒','🍋','🍋','🔔','💎','7️⃣', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀'],
    ['🍒','🍒','🍋','🍋','🔔','💎','7️⃣', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀'],
    ['🍒','🍒','🍋','🍋','🔔','💎','7️⃣', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀'],
]
PAYTABLE = {'🍒': 40, '🍋': 75, '🔔': 200, '💎': 1000, '7️⃣': 5000}
TWO_OF_A_KIND_PAY = 2

def spin():
    return [secrets.choice(strip) for strip in REELS]

def calculate_payout(result, bet):
    a, b, c = result
    if a == b == c and a != '🍀':
        mult = PAYTABLE.get(a, 0)
        return bet * mult, mult, 'three'
    pairs = (a == b) + (b == c) + (a == c)
    if pairs == 1 and '🍀' not in (a, b, c):
        return bet * TWO_OF_A_KIND_PAY, TWO_OF_A_KIND_PAY, 'two'
    return 0, 0, 'none'

# --- DICE ---
def play_dice(choice, target, bet):
    roll = round(secrets.randbelow(10000) / 100.0, 2)
    win = False
    mult = 0
    if choice == 'over' and roll > target:
        win = True; mult = 99 / (100 - target)
    elif choice == 'under' and roll < target:
        win = True; mult = 99 / target
    return roll, round(bet * mult) if win else 0, round(mult, 2)

# --- LIMBO ---
def play_limbo(target, bet):
    roll = round(99 / (secrets.randbelow(9900) / 100.0 + 1), 2)
    win = roll >= target
    return roll, round(bet * target) if win else 0, target

# --- KENO ---
def play_keno(picked, bet):
    pool = list(range(1, 11))
    drawn = []
    for _ in range(3):
        pick = secrets.choice(pool); drawn.append(pick); pool.remove(pick)
    matches = len(set(picked) & set(drawn))
    mult = {0:0, 1:0, 2:2, 3:10}.get(matches, 0)
    return drawn, matches, round(bet * mult), mult

# --- REALISTIC BLACKJACK ---
def get_deck():
    suits = ['♠', '♥', '♦', '♣']
    ranks = ['2','3','4','5','6','7','8','9','10','J','Q','K','A']
    deck = [{'suit': s, 'rank': r} for s in suits for r in ranks]
    random.shuffle(deck)
    return deck

def card_value(card):
    if card['rank'] in ['J', 'Q', 'K']: return 10
    if card['rank'] == 'A': return 11
    return int(card['rank'])

def hand_value(hand):
    total = sum(card_value(c) for c in hand)
    aces = sum(1 for c in hand if c['rank'] == 'A')
    while total > 21 and aces > 0:
        total -= 10; aces -= 1
    return total

def generate_crash_point():
    # 1% house edge formula (Real Provably Fair Crash math)
    r = secrets.randbelow(1000000) / 1000000.0
    if r == 0: return 100.00  # 1 in a million chance for 100x

    # Formula: (99 / (1 - r)) / 100
    crash = (99 / (1 - r)) / 100
    return max(1.00, round(crash, 2))

def generate_spin_strips(final_result):
    """Generates 20 symbols ending with the final result to create a scrolling effect."""
    strips = []
    all_symbols = ['🍒','🍋','🔔','💎','7️⃣', '🍀']
    for i in range(3):
        strip = [secrets.choice(all_symbols) for _ in range(20)]
        strip.append(final_result[i]) # The last item is the actual result
        strips.append(strip)
    return strips