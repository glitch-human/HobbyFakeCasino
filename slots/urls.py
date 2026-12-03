from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/spin/', views.spin_view, name='spin'),
    path('api/daily-bonus/', views.daily_bonus, name='daily_bonus'),
]