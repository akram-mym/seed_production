
from atexit import register
from django.urls import path
from myapp import views

app_name = 'myapp'


urlpatterns = [  
    
    path('db', views.dashboard, name='dashboard'),   # ← root URL  
    path('',views.user_logout ,name='user_logout'),
    path('home/', views.home, name='home'),    
    path('blogs/', views.blogs, name='blogs'),
    path('about/', views.about, name='about'),
    path('production/', views.production, name='production'),
    path('contact/', views.contact, name='contact'),
    
    path('add/', views.add, name='add'),   
    
    
    
    path('forget_password/', views.forget_password, name='forget_password'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('hotel-upload/', views.hotel_image_view, name='hotel_upload'),
    path('success/', views.success, name='success'),
    path('company-entry/', views.company_entry, name='company_entry'),
    path('employee-info/', views.Employee_Info1, name='Employee_Info'),
    

]
