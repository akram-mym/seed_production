from django.urls  import path
from . import views

app_name = 'worker'  # <-- add this line


urlpatterns = [
    path('attendences/', views.add_worker_attendance, name='add_worker_attendance'),
    path('attendence-list/', views.worker_attendance_list, name='worker_attendance_list'),
    path('attendence-search-list/', views.worker_attendance_search_list, name='worker_attendance_search_list'),
    path("attendences/lock/", views.lock_attendance_today, name="lock_attendance_today"),
    path('add-worker/', views.add_worker, name='add_worker'),
    path('worker-list/', views.worker_list, name='worker_list'),   
    path('delete-worker/<str:pk>/', views.delete_worker, name='delete_worker'),
    path('edit-worker/<str:pk>/', views.edit_worker, name='edit_worker'),
    path("attendance/mark-paid/",views.mark_attendance_paid,name="mark_attendance_paid"),
    
    path("last-7days-unpaid-attendance/", views.last_7days_unpaid_attendance, name="last_7days_unpaid_attendance")
     
    
    
]