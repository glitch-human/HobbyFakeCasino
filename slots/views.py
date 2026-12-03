import json
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction

from django.utils import timezone
from datetime import timedelta

from .models import Profile, Bet
from .game import spin, calculate_payout


@login_required
def index(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    recent_bets = Bet.objects.filter(user=request.user)[:10]
    return render(request, 'slots/index.html', {
        'balance': profile.balance,
        'recent_bets': recent_bets
    })


@login_required
@require_POST
def spin_view(request):
    try:
        data = json.loads(request.body)
        bet_amount = int(data.get('bet', 0))
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Invalid bet amount'}, status=400)

    if bet_amount <= 0:
        return JsonResponse({'error': 'Bet must be greater than 0'}, status=400)

    # Use transaction.atomic to lock the row and prevent double-clicks
    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(user=request.user)

        if profile.balance < bet_amount:
            return JsonResponse({'error': 'Insufficient balance'}, status=400)

        # 1. Spin
        result = spin()
        result_str = " ".join(result)

        # 2. Calculate payout
        win_amount, multiplier, kind = calculate_payout(result, bet_amount)

        # 3. Update balance
        profile.balance = profile.balance - bet_amount + win_amount
        profile.save()

        # 4. Log the bet
        Bet.objects.create(
            user=request.user,
            bet_amount=bet_amount,
            result=result_str,
            win_amount=win_amount,
            multiplier=multiplier,
            balance_after=profile.balance
        )

    return JsonResponse({
        'result': result,
        'win': win_amount,
        'multiplier': multiplier,
        'kind': kind,
        'balance': profile.balance
    })

@login_required
@require_POST
def daily_bonus(request):
    profile = Profile.objects.get(user=request.user)
    now = timezone.now()

    # Check if they already claimed it in the last 24 hours
    # (For testing, let's make it 1 minute! Change this to 24 hours later)
    if profile.last_bonus and now < profile.last_bonus + timedelta(minutes=1):
        time_left = (profile.last_bonus + timedelta(minutes=1)) - now
        return JsonResponse({'error': f'Wait {time_left.seconds} seconds.'}, status=400)

    profile.balance += 500
    profile.last_bonus = now
    profile.save()

    return JsonResponse({'balance': profile.balance})