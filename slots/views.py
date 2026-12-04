import json
import secrets
import random
import time
from datetime import timedelta

from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.utils import timezone

from .models import Profile, Bet, ChatMessage
from .game import (spin, calculate_payout, play_dice, play_limbo, play_keno,
                   get_deck, hand_value, generate_spin_strips)


# --- PAGES ---
@login_required
def lobby(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    return render(request, 'slots/lobby.html', {'balance': profile.balance})


@login_required
def game_page(request, game_name):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    context = {'balance': profile.balance}
    if game_name == 'blackjack' and 'bj_hand' in request.session:
        context['bj_state'] = json.dumps({
            'player_hand': request.session.get('bj_hand', []),
            'dealer_hand': request.session.get('bj_dealer', []),
            'status': request.session.get('bj_status', 'playing'),
            'bet': request.session.get('bj_bet', 0)
        })
    return render(request, f'slots/{game_name}.html', context)


# --- HELPERS ---
def _deduct_bet(request, bet):
    profile = Profile.objects.select_for_update().get(user=request.user)
    if profile.balance < bet:
        return None, JsonResponse({'error': 'Insufficient balance'}, status=400)
    profile.balance -= bet
    profile.save()
    return profile, None


def _add_winnings(profile, win_amount):
    profile.balance += win_amount
    profile.save()
    return profile.balance


# --- GAMES ---
@login_required
@require_POST
def spin_view(request):
    data = json.loads(request.body)
    bet = int(data.get('bet', 0))
    with transaction.atomic():
        profile, err = _deduct_bet(request, bet)
        if err: return err
        result = spin()
        win, mult, kind = calculate_payout(result, bet)
        new_balance = _add_winnings(profile, win)
        strips = generate_spin_strips(result)
        Bet.objects.create(user=request.user, bet_amount=bet, result=" ".join(result), win_amount=win, multiplier=mult,
                           balance_after=new_balance)
    return JsonResponse({'result': result, 'strips': strips, 'win': win, 'multiplier': mult, 'balance': new_balance})


@login_required
@require_POST
def api_dice(request):
    data = json.loads(request.body)
    bet, target, choice = int(data.get('bet')), float(data.get('target')), data.get('choice')
    with transaction.atomic():
        profile, err = _deduct_bet(request, bet)
        if err: return err
        roll, win, mult = play_dice(choice, target, bet)
        new_balance = _add_winnings(profile, win)
    return JsonResponse({'roll': roll, 'win': win, 'multiplier': mult, 'balance': new_balance})


@login_required
@require_POST
def api_limbo(request):
    data = json.loads(request.body)
    bet, target = int(data.get('bet')), float(data.get('target'))
    with transaction.atomic():
        profile, err = _deduct_bet(request, bet)
        if err: return err
        roll, win, mult = play_limbo(target, bet)
        new_balance = _add_winnings(profile, win)
    return JsonResponse({'roll': roll, 'win': win, 'multiplier': mult, 'balance': new_balance})


@login_required
@require_POST
def api_keno(request):
    data = json.loads(request.body)
    bet, picks = int(data.get('bet')), data.get('picks', [])
    with transaction.atomic():
        profile, err = _deduct_bet(request, bet)
        if err: return err
        drawn, matches, win, mult = play_keno(picks, bet)
        new_balance = _add_winnings(profile, win)
    return JsonResponse({'drawn': drawn, 'matches': matches, 'win': win, 'balance': new_balance})



@login_required
@require_POST
def api_plinko(request):
    try:
        data = json.loads(request.body or '{}')
        bet = int(data.get('bet', 0))
        risk = data.get('risk', 'low')
    except (ValueError, TypeError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid request'}, status=400)

    if bet < 1:
        return JsonResponse({'error': 'Bet must be at least 1'}, status=400)

    if risk not in ('low', 'high'):
        return JsonResponse({'error': 'Invalid risk setting'}, status=400)

    mults_low = [
        15, 5, 2, 1.2, 0.8, 0.5, 0.3,
        0.5, 0.8, 1.2, 2, 5, 15
    ]

    mults_high = [
        100, 20, 5, 2, 0.2, 0.2, 0.2,
        0.2, 0.2, 2, 5, 20, 100
    ]

    with transaction.atomic():
        profile, err = _deduct_bet(request, bet)

        if err:
            return err

        # Generate the same 12-step path used by the Plinko board.
        path = [
            secrets.randbelow(2)
            for _ in range(12)
        ]

        # Each right step moves the ball one half-spacing to the right.
        right_steps = sum(path)
        mults = mults_high if risk == 'high' else mults_low

        multiplier = mults[right_steps]
        win = round(bet * multiplier)

        new_balance = _add_winnings(profile, win)

    return JsonResponse({
        'path': path,
        'win': win,
        'multiplier': multiplier,
        'balance': new_balance
    })


@login_required
@require_POST
def daily_bonus(request):
    profile = Profile.objects.get(user=request.user)
    now = timezone.now()
    if profile.last_bonus and now < profile.last_bonus + timedelta(minutes=1):
        return JsonResponse({'error': 'Wait a bit.'}, status=400)
    profile.balance += 500
    profile.last_bonus = now
    profile.save()
    return JsonResponse({'balance': profile.balance})


# --- CRASH ---
@login_required
@require_POST
def get_crash_point(request):
    data = json.loads(request.body)
    bet = int(data.get('bet', 0))
    with transaction.atomic():
        profile, err = _deduct_bet(request, bet)
        if err: return err
        r = secrets.randbelow(1000000) / 1000000.0
        crash_point = max(1.0, round(99 / (1 - r), 2))
        if r == 0: crash_point = 100.0
        request.session['crash_start'] = time.time()
        request.session['crash_bet'] = bet
    return JsonResponse({'crash_point': crash_point, 'balance': profile.balance})


@login_required
@require_POST
def crash_cashout(request):
    if 'crash_start' not in request.session:
        return JsonResponse({'error': 'No active round'}, status=400)
    bet = request.session.get('crash_bet', 0)
    start_time = request.session.get('crash_start')
    elapsed = time.time() - start_time
    current_multiplier = round((1.05 ** elapsed), 2)
    if current_multiplier > 100: current_multiplier = 100.00
    win_amount = round(bet * current_multiplier)
    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(user=request.user)
        profile.balance += win_amount
        profile.save()
    del request.session['crash_start']
    return JsonResponse({'win': win_amount, 'balance': profile.balance, 'cashed_at': current_multiplier})



# --- MINES ---
def mines_multiplier(mines, gems_found):
    multiplier = 1.0

    for i in range(gems_found):
        multiplier *= (25 - i) / (25 - mines - i)

    return round(multiplier * 0.99, 2)


def clear_mines_session(request):
    for key in (
        'mines_active',
        'mines_bet',
        'mines_count',
        'mines_hit',
        'mines_locs',
    ):
        request.session.pop(key, None)


@login_required
@require_POST
def api_mines(request):
    try:
        data = json.loads(request.body or '{}')
        bet = int(data.get('bet', 0))
        mines = int(data.get('mines', 1))
        tile_index = int(data.get('tile_index', -1))
    except (ValueError, TypeError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid request'}, status=400)

    if bet < 1:
        return JsonResponse({'error': 'Invalid bet'}, status=400)

    if not 1 <= mines <= 24:
        return JsonResponse({'error': 'Invalid mine count'}, status=400)

    if not 0 <= tile_index < 25:
        return JsonResponse({'error': 'Invalid tile'}, status=400)

    # Start a new round on the first tile click.
    if not request.session.get('mines_active', False):
        with transaction.atomic():
            profile = Profile.objects.select_for_update().get(
                user=request.user
            )

            if profile.balance < bet:
                return JsonResponse(
                    {'error': 'Insufficient balance'},
                    status=400
                )

            profile.balance -= bet
            profile.save()

            request.session['mines_active'] = True
            request.session['mines_bet'] = bet
            request.session['mines_count'] = mines
            request.session['mines_hit'] = []
            request.session['mines_locs'] = secrets.SystemRandom().sample(
                range(25), mines
            )

    hit_list = request.session.get('mines_hit', [])
    mine_locs = request.session.get('mines_locs', [])
    mines = request.session.get('mines_count', 1)

    if tile_index in hit_list:
        return JsonResponse(
            {'error': 'Tile already clicked'},
            status=400
        )

    hit_list.append(tile_index)
    request.session['mines_hit'] = hit_list

    if tile_index in mine_locs:
        profile = Profile.objects.get(user=request.user)
        clear_mines_session(request)

        return JsonResponse({
            'hit_mine': True,
            'balance': profile.balance
        })

    gems_found = len(hit_list)
    multiplier = mines_multiplier(mines, gems_found)

    return JsonResponse({
        'hit_mine': False,
        'multiplier': multiplier,
        'gems_found': gems_found
    })


@login_required
@require_POST
def mines_cashout(request):
    if not request.session.get('mines_active', False):
        return JsonResponse(
            {'error': 'No active game'},
            status=400
        )

    gems_found = len(request.session.get('mines_hit', []))
    bet = request.session.get('mines_bet', 0)
    mines = request.session.get('mines_count', 1)

    if gems_found < 1:
        return JsonResponse(
            {'error': 'Find at least one gem before cashing out'},
            status=400
        )

    # Calculate payout on the server. Never trust a browser multiplier.
    multiplier = mines_multiplier(mines, gems_found)
    win = round(bet * multiplier)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        profile.balance += win
        profile.save()

        new_balance = profile.balance

    clear_mines_session(request)

    return JsonResponse({
        'win': win,
        'balance': new_balance,
        'multiplier': multiplier
    })


# --- BLACKJACK ---
@login_required
@require_POST
def bj_deal(request):
    data = json.loads(request.body)
    bet = int(data.get('bet', 0))
    with transaction.atomic():
        profile, err = _deduct_bet(request, bet)
        if err: return err
        deck = get_deck()
        p_hand = [deck.pop(), deck.pop()]
        d_hand = [deck.pop(), deck.pop()]
        request.session['bj_hand'] = p_hand
        request.session['bj_dealer'] = d_hand
        request.session['bj_deck'] = deck
        request.session['bj_bet'] = bet
        request.session['bj_status'] = 'playing'
        p_total = hand_value(p_hand)
        if p_total == 21:
            request.session['bj_status'] = 'player_blackjack'
    return JsonResponse({
        'player_hand': p_hand, 'player_total': p_total,
        'dealer_hand': [d_hand[0], {'suit': '?', 'rank': '?'}],
        'dealer_total': hand_value([d_hand[0]]),
        'balance': profile.balance, 'status': request.session['bj_status']
    })


@login_required
@require_POST
def bj_hit(request):
    if 'bj_hand' not in request.session: return JsonResponse({'error': 'No active game'}, status=400)
    deck = request.session['bj_deck']
    p_hand = request.session['bj_hand']
    p_hand.append(deck.pop())
    request.session['bj_hand'] = p_hand
    request.session['bj_deck'] = deck
    total = hand_value(p_hand)
    status = 'playing'
    if total > 21:
        status = 'player_bust'
    elif total == 21:
        status = 'player_21'
    request.session['bj_status'] = status
    return JsonResponse({'player_hand': p_hand, 'player_total': total, 'status': status})


@login_required
@require_POST
def bj_stand(request):
    if 'bj_hand' not in request.session: return JsonResponse({'error': 'No active game'}, status=400)
    deck = request.session['bj_deck']
    p_hand = request.session['bj_hand']
    d_hand = request.session['bj_dealer']
    bet = request.session['bj_bet']
    while hand_value(d_hand) < 17:
        d_hand.append(deck.pop())
    p_total = hand_value(p_hand)
    d_total = hand_value(d_hand)
    win = 0
    status = 'dealer_win'
    if d_total > 21:
        win = bet * 2; status = 'dealer_bust'
    elif p_total > d_total:
        win = bet * 2; status = 'player_win'
    elif p_total == d_total:
        win = bet; status = 'push'
    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(user=request.user)
        profile.balance += win
        profile.save()
    del request.session['bj_hand']
    return JsonResponse({
        'dealer_hand': d_hand, 'dealer_total': d_total,
        'win': win, 'balance': profile.balance, 'status': status
    })


# --- CHAT ---
@login_required
@require_POST
def send_chat(request):
    data = json.loads(request.body)
    msg = data.get('message', '').strip()[:200]
    if not msg: return JsonResponse({'error': 'Empty'}, status=400)
    ChatMessage.objects.create(user=request.user, message=msg)
    if ChatMessage.objects.count() > 50:
        oldest = ChatMessage.objects.last()
        if oldest: oldest.delete()
    return JsonResponse({'status': 'ok'})


@login_required
def get_chat(request):
    messages = ChatMessage.objects.all()[:30]
    data = [{'user': m.user.username, 'message': m.message, 'time': m.created_at.strftime("%H:%M")} for m in
            reversed(messages)]
    return JsonResponse({'messages': data})

def privacy_policy(request):
    return render(request, 'slots/privacy.html')

def terms_of_service(request):
    return render(request, 'slots/terms.html')