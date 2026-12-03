import secrets

REELS = [
    ['🍒', '🍒', '🍋', '🍋', '🔔', '💎', '7️⃣', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀'],
    ['🍒', '🍒', '🍋', '🍋', '🔔', '💎', '7️⃣', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀'],
    ['🍒', '🍒', '🍋', '🍋', '🔔', '💎', '7️⃣', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀', '🍀'],
]

PAYTABLE = {
    '🍒': 40,
    '🍋': 75,
    '🔔': 200,
    '💎': 1000,
    '7️⃣': 5000,
}

TWO_OF_A_KIND_PAY = 2


def spin():
    return [secrets.choice(strip) for strip in REELS]


def calculate_payout(result, bet):
    a, b, c = result

    # 3 of a kind
    if a == b == c and a != '🍀':
        mult = PAYTABLE.get(a, 0)
        return bet * mult, mult, 'three'

    # 2 of a kind
    pairs = (a == b) + (b == c) + (a == c)
    if pairs == 1 and '🍀' not in (a, b, c):
        return bet * TWO_OF_A_KIND_PAY, TWO_OF_A_KIND_PAY, 'two'

    return 0, 0, 'none'