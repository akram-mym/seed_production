# seed_growers/urls.py

from django.urls import path
from . import views

app_name = 'seed_growers'

urlpatterns = [
    # ========================================================================
    # SEED GROWER LIST
    # ========================================================================    
    path('growers/', views.grower_list, name='grower_list'),
    
    # ✅ Use LLordID (string) as primary key
    path('growers/<str:llord_id>/edit/', views.grower_edit, name='grower_edit'),
    # path('growers/<str:llord_id>/delete/', views.grower_delete, name='grower_delete'),
    path('grower/edit-ajax/', views.grower_edit_ajax, name='grower_edit_ajax'),
    
    # ========================================================================
    # CG BILL (Payment)
    # ========================================================================
    path('bills/', views.cg_bill_list, name='cg_bill_list'),
    path('bills/sms/<str:bill_no>/', views.cg_bill_sms_send, name='cg_bill_sms_send'),
    path('bills/date-search/', views.bill_date_search, name='bill_date_search'),
    path('bills/add/', views.cg_bill_create, name='cg_bill_create'),
    path('bills/<str:bill_no>/edit/', views.cg_bill_edit, name='cg_bill_edit'),
    path('bills/<str:bill_no>/delete/', views.cg_bill_delete, name='cg_bill_delete'),
    path('bills/<int:pk>/detail/', views.cg_bill_detail, name='cg_bill_detail'),
    path('bills/total/', views.cgbill_total_bill, name='cgbill_total_bill'),
    path('bills/total/export/pdf/', views.total_cg_export_pdf, name='total_cg_export_pdf'),

    # ========================================================================
    # CG BILL NOTIFICATION
    # ========================================================================
    path('notify-cgbill/', views.notify_cgbill_change,   name='notify_cgbill_change'),
    path('cgbill-today/',  views.cgbill_today_summary,    name='cgbill_today_summary'),
    path('test-email/',    views.test_email,              name='test_email'),
    
    
    # ========================================================================
    # SEED SEND TO SPPC
    # ========================================================================
    path('seed-send/', views.seed_send_to_sppc, name='seed_send_to_sppc'),
    path('seed-send/list/', views.seed_send_to_sppc_list, name='seed_send_to_sppc_list'),
    path('seed-send/<int:id>/edit/', views.seed_send_to_sppc_edit, name='seed_send_to_sppc_edit'),
    path('seed-send/<int:id>/delete/', views.seed_send_to_sppc_delete, name='seed_send_to_sppc_delete'),
    path('seed-send/export/excel/', views.export_seed_send_excel, name='seed_export_excel'),
    path('seed-send/export/pdf/', views.export_seed_send_pdf, name='seed_export_pdf'),
    path('seed-send/export/word/<str:cg>/', views.export_cg_word, name='export_cg_word'),

   # ========================================================================
   # Seed SPPC Chart
   #========================================================================
    path('seed-sppc-chart/', views.seed_send_to_sppc_chart, name='seed_send_to_sppc_chart'),


    
    # ========================================================================
    # CG BANK
    # ========================================================================
    path('banks/', views.cg_bank_list, name='cg_bank_list'),
    path('banks/add/', views.cg_bank_add, name='cg_bank_add'),
    path('banks/<int:pk>/edit/', views.cg_bank_edit, name='cg_bank_edit'),
    path('banks/<int:pk>/delete/', views.cg_bank_delete, name='cg_bank_delete'),
    
    # ========================================================================
    # SEED PRODUCTION
    # ========================================================================
    path('production/', views.seed_production_info_list, name='seed_production_info_list'),
    path('production/add/', views.seed_production_info_add, name='seed_production_info_add'),
    path('production/<int:pk>/edit/', views.seed_production_info_edit, name='seed_production_info_edit'),
    path('production/<int:pk>/delete/', views.seed_production_info_delete, name='seed_production_info_delete'),
    path('production/due/', views.sp_totalDue_bill, name='sp_totalDue_bill'),
    path('production/report/', views.seed_grower_report, name='seed_grower_report'),
    
    # ========================================================================
    # INVOICE
    # ========================================================================
    path('invoice/search/', views.invoice_search, name='invoice_search'),
    
    # ========================================================================
    # TOOLS
    # ========================================================================
    path('tools/dangerous/', views.dangerous_tools, name='dangerous_tools'),
]