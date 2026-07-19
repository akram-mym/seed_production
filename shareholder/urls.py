
from django.urls import path
from shareholder import views

app_name = 'shareholder'

urlpatterns = [
    path('create/', views.create_primary_share_invest,name='create_primary_share_invest'),
    path('list/', views.primary_share_invest_list,name='primary_share_invest_list'),
    path('update/<int:pk>/', views.primary_share_invest_update,name='primary_share_invest_update'),
    path('delete/<int:pk>/', views.primary_share_invest_delete,name='primary_share_invest_delete'),
    
    #Business ShareInvest 
    
    path('create-business/', views.create_business_share_invest, name='create_business_share_invest'),
    path('list-business/', views.list_business_share_invest, name='list_business_share_invest'),       
    path('update-business/<int:pk>/', views.update_bussiness_share_invest,name='update_bussiness_share_invest'),
    path('delete-business/<int:pk>/', views.delete_bussiness_share_invest,name='delete_bussiness_share_invest'),
    path('view-business/<int:pk>/', views.view_bussiness_share_invest,name='view_bussiness_share_invest'),
    
    path('shareholder-list/', views.shareholder_list, name='shareholder_list'),
    path('ajax/total-share/<int:landlord_id>/', views.get_total_share_invest, name='ajax_total_share'),
]
