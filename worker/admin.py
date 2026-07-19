from django.contrib import admin

from worker.models import Worker_Attendance

# Register your models here.

@admin.register(Worker_Attendance)
class Worker_AttendanceAdmin(admin.ModelAdmin):
    list_display = ('worker', 'date','daily_salary','present' ,'bill_status', 'block')
    