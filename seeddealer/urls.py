from django.urls import path,include
from seeddealer import views

app_name = 'seeddealer'

urlpatterns = [
    # path('dealer-list/', views.dealer_list, name='dealer_list'),
    path('zillas/', views.zilla_list, name='zilla_list'),
    path('zillas/add/', views.zilla_create, name='zilla_create'),
    path('zillas/<str:pk>/edit/', views.zilla_update, name='zilla_update'),
    path('zillas/<str:pk>/delete/', views.zilla_delete, name='zilla_delete'),
    
    path('zillas/<str:zilla_id>/upazilas/', views.search_list_upazila, name='search_list_upazila'),

    
    path('upazilas/', views.upazila_list, name='upazila_list'),
    path('upazilas/add/', views.upazila_create, name='upazila_create'),
    path('upazilas/<str:pk>/edit/', views.upazila_update, name='upazila_update'),
    path('upazilas/<str:pk>/delete/', views.upazila_delete, name='upazila_delete'),
    path('search-upazila/', views.search_upazila, name='search_upazila'),
    path('search-zila/', views.search_zila, name='search_zila'),
    
    path('farmers/', views.farmer_list, name='farmer_list'),
    path('farmers/add/', views.farmer_create, name='farmer_create'),
    path('farmers/<str:pk>/edit/', views.farmer_update, name='farmer_update'),
    path('farmers/<str:pk>/delete/', views.farmer_delete, name='farmer_delete'),
    
    path('farmer-productions/', views.farmer_production_detail_list, name='farmer_production_detail_list'),
    path('farmer-productions/add/', views.farmer_production_detail_create, name='farmer_production_detail_create'),
    path('farmer-products/<str:farmer_code>/update/',views.farmer_production_detail_update,name='farmer_production_detail_update'),
    
    
]
