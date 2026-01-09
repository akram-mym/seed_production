
# common/utils.py
from django.utils import timezone
from account.models import Employee_Info

def birth_day():
    """
    Returns employees whose birthday is today
    """
    today = timezone.localdate()  # timezone safe
    birthday_employees = Employee_Info.objects.filter(
        em_Birth_Date__month=today.month,
        em_Birth_Date__day=today.day
    ).order_by('em_Name')  # optional: sort by name
    return birthday_employees
