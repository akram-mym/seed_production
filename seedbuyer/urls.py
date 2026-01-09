from django.urls  import path
from . import views

app_name = 'seedbuyer'  # <-- add this line


urlpatterns = [
   path('seedbuyer-list/', views.seed_buyer_company_list, name='seed_buyer_company_list'),     
   path('sbc-ajax/edit/', views.sbc_edit_ajax, name='sbc_edit_ajax'),
   
   # Billing URLs (example)
    path('bill-date-search/', views.bill_date_search, name='bill_date_search'),
    path('bill/', views.sbc_bill_list, name='sbc_bill_list'),
    path('bill/add/', views.sbc_bill_create, name='sbc_bill_create'),
    path('bill/edit/<str:bill_no>/', views.sbc_bill_edit, name='sbc_bill_edit'),
    path('bill/delete/<str:bill_no>/', views.sbc_bill_delete, name='sbc_bill_delete'),
   
]