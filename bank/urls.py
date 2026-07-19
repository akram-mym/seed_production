from django.urls import path
from . import views

app_name = 'bank'

urlpatterns = [
    path('bank/', views.bank_list, name='bank_list'),
    path('bank/add/', views.bank_add, name='bank_add'),
    path('bank/<int:pk>/details/', views.bank_view_details, name='bank_view_details'),
    path('bank/edit/<int:pk>/', views.bank_edit, name='bank_edit'),
    path('bank/delete/<int:pk>/', views.bank_delete, name='bank_delete'),
    
    path('bank-dashboard/', views.pro_bank_dashboard, name='pro_bank_dashboard'),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path('cheque_generate/', views.cheque_generate, name='cheque_generate'),
    path('cheque_list/', views.cheque_list, name='cheque_list'),
    path('cheque_create/', views.cheque_create, name='cheque_create'),
    path('cheque/print/<str:cheque_no>/', views.cheque_print, name='cheque_print'),
    path('statistics/', views.cheque_statistics, name='cheque_statistics'),
    
    
    # Cheque detail and related views
    path('cheque/<int:pk>/', views.cheque_detail, name='cheque_detail'),
    path('cheque/<int:pk>/edit/', views.cheque_edit, name='cheque_edit'),
    # path('cheque/<int:pk>/print/', views.cheque_print, name='cheque_print'), # some problem
    path('cheque/<int:pk>/delete/', views.cheque_delete, name='cheque_delete'),
    path('cheque/<int:pk>/mark-used/', views.cheque_mark_used, name='cheque_mark_used'),
    path('cheque/<int:pk>/history/', views.cheque_history, name='cheque_history'),
    path('cheque/<int:pk>/verify/', views.cheque_verify, name='cheque_verify'),
    path('cheque_update_status/<int:pk>/', views.cheque_update_status, name='cheque_update_status'),
    
    # Bulk actions and exports
    path('cheque/bulk-action/', views.cheque_bulk_action, name='cheque_bulk_action'),
    path('cheque/export/', views.cheque_export, name='cheque_export'),
    path('cheque/stats/', views.cheque_stats, name='cheque_stats'),
    
    path('transactions/', views.transaction_list, name='transaction_list'),
    path('transaction/create/', views.transaction_create, name='transaction_create'),
    path('transaction/<int:pk>/edit/', views.transaction_update, name='transaction_update'),
    path('transaction/<int:pk>/delete/', views.transaction_delete, name='transaction_delete'),
    #path('transaction/<int:pk>/', views.transaction_detail, name='transaction_detail'),
    
    path('ajax/load-cheques/', views.load_cheques, name='ajax_load_cheques'),
    
    # path('transactions/', views.TransactionListView.as_view(), name='transaction_list'),
    
]
