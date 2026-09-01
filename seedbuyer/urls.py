from django.urls  import path
from . import views

app_name = 'seedbuyer'  # <-- add this line


urlpatterns = [
   path('seedbuyer-list/', views.seed_buyer_company_list, name='seed_buyer_company_list'),     
   path('sbc-ajax/edit/', views.sbc_edit_ajax, name='sbc_edit_ajax'),
   
   # Billing URLs (example)
    path('bill-date-search/', views.bill_date_search, name='bill_date_search'),
    path('bill/', views.sbc_bill_list, name='sbc_bill_list'),
    path('bill-analysis/', views.bill_analysis_with_filter, name='bill_analysis'),
    path('bill/add/', views.sbc_bill_create, name='sbc_bill_create'),
    path('bill/edit/<str:bill_no>/', views.sbc_bill_edit, name='sbc_bill_edit'),
    path('bill/delete/<str:bill_no>/', views.sbc_bill_delete, name='sbc_bill_delete'),
    path('total-bill/', views.sbc_total_bill, name='sbc_total_bill'),
    path('buyer/<str:buyer_id>/', views.sbc_buyer_bill_detail, name='sbc_buyer_bill_detail'),
    
    # SeedRate Bill
    path('sbc-SeedRatebill/', views.sbc_seed_rate_bill_list, name='sbc_seed_rate_bill_list'),
    path('sbc-SeedRatebill/create/', views.sbc_seed_rate_bill_create, name='sbc_seed_rate_bill_create'),
    path('sbc-SeedRatebill/<str:bill_no>/edit/', views.sbc_seed_rate_bill_update, name='sbc_seed_rate_bill_update'),
    path('sbc-SeedRatebill/<str:bill_no>/delete/', views.sbc_seed_rate_bill_delete, name='sbc_seed_rate_bill_delete'),
    path('sbc-SeedRatebill/<str:bill_no>/Sbill/', views.sbc_seed_rate_bill_detail, name='sbc_seed_rate_bill_detail'),
    
    path('loss-profit-info/', views.seed_loss_profit_info, name='seed_loss_profit_info'),
    
    # Detail
    path('bills/<str:bill_no>/', views.sbc_bill_detail, name='sbc_bill_detail'),
    # Export CSV ⭐ (Your main requirement)
    path('export/csv/', views.export_sbc_bill_csv, name='export_sbc_bill_csv'),    
    # Export CSV with filters (optional)
    path('export/csv/filtered/', views.export_sbc_bill_csv_filtered, name='export_sbc_bill_csv_filtered'),
    
   
]