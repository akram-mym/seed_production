
from django.urls import path,include
from land import views

app_name = 'land'

urlpatterns = [
    
path('landlords/', views.landlord_list, name='landlord_list'),
# path('landlords/create/', views.landlord_create, name='landlord_create'),
# path('landlords/<int:pk>/', views.landlord_detail, name='landlord_detail'),
# path('landlords/<int:pk>/edit/', views.landlord_edit, name='landlord_edit'),
# path('landlords/<int:pk>/delete/', views.landlord_delete, name='landlord_delete'),
# path('landlords/<int:pk>/properties/', views.landlord_properties, name='landlord_properties'),
# path('landlords/print/', views.landlord_print, name='landlord_print'),
# path('landlords/export/', views.landlord_export, name='landlord_export'),
path('landlords/<str:pk>/send-message/', views.send_message, name='send_message'),

# Land Measurement URLs
path('land-measure/add/', views.landmeasure_create, name='landmeasure_create'),
path('land-measure/<int:pk>/edit/', views.landmeasure_update, name='landmeasure_update'),
path('land-measure/<int:pk>/print/', views.landmeasure_print, name='landmeasure_print'),
path('land-measures/', views.land_measure_list, name='land_measure_list'),
path('land-measures/<str:plot_no>/delete/', views.landmeasure_delete, name='landmeasure_delete'),
path('land-measures/plot-to-plot/', views.plot_to_plot, name='plot_to_plot'),
path('land-measure/<int:pk>/', views.landmeasure_detail, name='landmeasure_detail'),
path('search-landlord-land/', views.search_landlord_land, name='search_landlord_land'),
path('search-landlord-land-bill/', views.search_landlord_land_bill, name='search_landlord_land_bill'),

path('land-owner-bills/', views.land_owner_bill_list, name='land_owner_bill_list'),
path('land-owner-bill/add/', views.land_owner_bill_add, name='land_owner_bill_add'),
path('land-owner-bill/<int:pk>/edit/', views.land_owner_bill_form, name='land_owner_bill_form'),
path('land-owner-bill/<int:pk>/delete/', views.land_owner_bill_delete, name='land_owner_bill_delete'),

#try to add bill
path('land-measure/<int:pk>/add-bill/', views.add_landmeasure_bill, name='add_landmeasure_bill'),

path('ajax/get-landlord-details/<int:landlord_id>/', 
         views.get_landlord_details, 
         name='get_landlord_details'),

]