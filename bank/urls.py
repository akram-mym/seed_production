from django.urls import path
from . import views

app_name = 'bank'

urlpatterns = [
    path('bank/', views.bank_list, name='bank_list'),
    path('bank/add/', views.bank_add, name='bank_add'),
    path('bank/edit/<int:pk>/', views.bank_edit, name='bank_edit'),
    path('bank/delete/<int:pk>/', views.bank_delete, name='bank_delete'),
]
