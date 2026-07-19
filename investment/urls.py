
from django.urls import path

from investment import views

app_name = 'investment'

urlpatterns = [
    path('investment-list', views.investment_list, name='investment_list'),  # Main    
    path('create/', views.investment_create, name='investment_create'),
    path('edit/<int:pk>/', views.investment_update, name='investment_update'),
    path('delete/<int:pk>/', views.investment_delete, name='investment_delete'),
    path('model/<int:pk>/', views.investment_model, name='investment_model'),
    path('investment-dashboard/', views.dashboard_view, name='dashboard_view'),
    
    # own invest
    path('own-investment-list', views.own_investment_list, name='own_investment_list'),  # Main    
    path('own-invest-create/', views.own_investment_create, name='own_investment_create'),
    path('own-inest/edit/<int:pk>/', views.own_investment_update, name='own_investment_update'),
    path('own-invest-delete/<int:pk>/', views.own_investment_delete, name='own_investment_delete'),
    path('own-model/<int:pk>/', views.own_investment_model, name='own_investment_model'),
    
    
    # balance Sheet
    path('balance-sheet-o1/', views.balance_sheet_01, name='balance_sheet_01'),
    
]
