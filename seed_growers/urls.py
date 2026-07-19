from django.urls  import path
from . import views

app_name = 'seed_growers'  # <-- add this line


urlpatterns = [
   path('seed_growers_list/', views.seed_growers_list, name='seed_growers_list'),     
   
   path('dangerous-tools/', views.dangerous_tools, name='dangerous_tools'),
   
   path('growers/', views.grower_list, name='grower_list'),
   path('grower/edit-ajax/', views.grower_edit_ajax, name='grower_edit_ajax'),
  
   path('bill-date-search/', views.bill_date_search, name='bill_date_search'),
   path('bill/', views.cg_bill_list, name='cg_bill_list'),
   path('bill/add/', views.cg_bill_create, name='cg_bill_create'),
   path('bill/edit/<str:bill_no>/', views.cg_bill_edit, name='cg_bill_edit'),
   path('bill/delete/<str:bill_no>/', views.cg_bill_delete, name='cg_bill_delete'),
   
   path('total-bill/', views.cgbill_total_bill, name='cgbill_total_bill'),
   path('total-bill/export/pdf/', views.total_cg_export_pdf, name='total_cg_export_pdf'),
   
   # path('seed-send-to-sppc/',views.seed_send_to_sppc,name='seed_send_to_sppc'),
   path('seed-send/', views.seed_send_to_sppc, name='seed_send_to_sppc'),
   path('seed-send/list/', views.seed_send_to_sppc_list, name='seed_send_to_sppc_list'),
   path('seed-send/edit/<int:id>/', views.seed_send_to_sppc_edit, name='seed_send_to_sppc_edit'),
   path('seed-send/delete/<int:id>/', views.seed_send_to_sppc_delete, name='seed_send_to_sppc_delete'),
   
   path('banks/', views.cg_bank_list, name='cg_bank_list'),
   path('banks/add/', views.cg_bank_add, name='cg_bank_add'),
   path('banks/<int:pk>/edit/', views.cg_bank_edit, name='cg_bank_edit'),
   path('banks/<int:pk>/delete/', views.cg_bank_delete, name='cg_bank_delete'),
   
    path('seed-grower-report/',views.seed_grower_report,name='seed_grower_report'),
    
    path('export-cg-word/<str:cg>/', views.export_cg_word, name='export_cg_word'),
   
   
   path('invoice/search/', views.invoice_search, name='invoice_search'),
   
   path('seed-production-info/', views.seed_production_info_list, name='seed_production_info_list'),
   path('seed-production-info/add/', views.seed_production_info_add, name='seed_production_info_add'),
   path('seed-production-info/edit/<int:pk>/', views.seed_production_info_edit, name='seed_production_info_edit'),
   path('seed-production-info/delete/<int:pk>/', views.seed_production_info_delete, name='seed_production_info_delete'),
   
   path('export/excel/', views.export_seed_send_excel, name='seed_export_excel'),
   path('export/pdf/', views.export_seed_send_pdf, name='seed_export_pdf'),
  

    
]
