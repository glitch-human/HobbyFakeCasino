from django.urls import path
from . import views

urlpatterns = [
    path('', views.lobby, name='lobby'),
    path('daily-bonus/', views.daily_bonus, name='daily_bonus'),
    path('slots/', views.game_page, {'game_name': 'index'}, name='slots_game'),
    path('<str:game_name>/', views.game_page, name='game_page'),

    # APIs
    path('api/spin/', views.spin_view, name='spin'),
    path('api/dice/', views.api_dice, name='api_dice'),
    path('api/limbo/', views.api_limbo, name='api_limbo'),
    path('api/keno/', views.api_keno, name='api_keno'),
    path('api/plinko/', views.api_plinko, name='api_plinko'),
    path('api/crash-point/', views.get_crash_point, name='crash_point'),
    path('api/crash-cashout/', views.crash_cashout, name='crash_cashout'),

    # Blackjack APIs
    path('api/bj-deal/', views.bj_deal, name='bj_deal'),
    path('api/bj-hit/', views.bj_hit, name='bj_hit'),
    path('api/bj-stand/', views.bj_stand, name='bj_stand'),
    path('api/chat/send/', views.send_chat, name='send_chat'),
    path('api/chat/get/', views.get_chat, name='get_chat'),
    path('api/mines/', views.api_mines, name='api_mines'),
    path('api/mines-cashout/', views.mines_cashout, name='mines_cashout'),
    path('daily-bonus/', views.daily_bonus, name='daily_bonus'),
    path('privacy/', views.privacy_policy, name='privacy'),
    path('terms/', views.terms_of_service, name='terms'),
]