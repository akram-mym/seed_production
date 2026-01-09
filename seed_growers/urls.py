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
   
   path('banks/', views.cg_bank_list, name='cg_bank_list'),
   path('banks/add/', views.cg_bank_add, name='cg_bank_add'),
   path('banks/<int:pk>/edit/', views.cg_bank_edit, name='cg_bank_edit'),
   path('banks/<int:pk>/delete/', views.cg_bank_delete, name='cg_bank_delete'),
   
   
   path('invoice/search/', views.invoice_search, name='invoice_search'),

    
]
