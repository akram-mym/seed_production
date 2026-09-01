from django.urls import path
from . import views

app_name = 'bills'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('analysis/', views.analysis, name='analysis'),
]