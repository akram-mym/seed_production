
from account.models import Landlord

# Create your views here.f
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Worker_Attendance
from django.core.paginator import Paginator

from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from django.db.models import F, Count, Sum, Avg, Q
from django.core.paginator import Paginator

from .models import Worker_Attendance
from .forms import WorkerAttendanceForm


@login_required
def add_worker_attendance(request):
    """
    Bulk add/update worker attendance.
    If attendance for today already exists, show it read-only.
    Locked records cannot be edited.
    """
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_block = user_profile.blockid
    
    
    entryperson = user_profile.login_emp
    user_byear = user_profile.byear

    today = timezone.localdate()
   
    # Check if attendance for today already exists
    attendance_qs = Worker_Attendance.objects.filter(date=today, com_id=user_com_id)
    attendance_exists = attendance_qs.exists()

    # If exists, we will show existing records and disable edits
    is_locked = attendance_exists or Worker_Attendance.objects.filter(date=today, locked=True).exists()

    # Get all category=6 workers
    workers = Landlord.objects.filter(category=6, 
                                      b_id=user_block,
                                      com_id=user_com_id,
                                      status='ON',
                                      ).order_by("LName")

    # Map existing attendance by worker
    attendance_map = {att.worker.LLordID: att for att in attendance_qs}

    # Annotate workers with is_present and daily_salary
    for worker in workers:
        attendance = attendance_map.get(worker.LLordID)
        if attendance:
            worker.is_present = attendance.present
            worker.daily_salary = attendance.daily_salary
        else:
            worker.is_present = False
            worker.daily_salary = 0

    # If attendance already exists, do not allow POST edits
    if request.method == "POST":
        if is_locked:
            messages.error(request, "Attendance for today is already recorded or locked. You cannot submit changes.")
            return redirect("worker:add_worker_attendance")

        # Get list of worker IDs marked present
        selected_worker_ids = request.POST.getlist("present")  

        # Update or create attendance records         
        for worker in workers:
            attendance = attendance_map.get(worker.LLordID)
            is_present = (worker.LLordID in selected_worker_ids)
            worker_salary = request.POST.get(f"salary_{worker.LLordID}", 0)
            
            user_block_instance = user_profile.blockid
            
            if attendance:
                attendance.present = is_present
                attendance.daily_salary = worker_salary
                attendance.rtime = timezone.now()
            else:
                attendance = Worker_Attendance(
                    worker=worker,
                    date=today,
                    present=is_present,
                    bill_status = 'UnPaid',
                    daily_salary=worker_salary,
                    entryperson=entryperson,
                    byear=user_byear,
                    
                    block= user_block_instance,
                    com_id=user_com_id,
                    rtime=timezone.now(),
                )
            attendance.save()

        messages.success(request, "Attendance saved successfully.")
        return redirect("worker:worker_attendance_list")

    context = {
        "workers": workers,
        "today": today,
        "is_locked": is_locked,
    }
    return render(request, "worker/attendance/worker_attendences_form.html", context)



@login_required
def worker_attendance_list(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id

    q = request.GET.get('q')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    page_size = request.GET.get('page_size') or 10  # default page size

    attendance_qs = (
        Worker_Attendance.objects
        .filter(com_id=user_com_id,present=True,bill_status='UnPaid')
        .select_related("worker", "entryperson", "block")
        .order_by("-date", "worker__LName")
    )

    if q:
        attendance_qs = attendance_qs.filter(
            Q(worker__LLordID__icontains=q) |
            Q(worker__FName__icontains=q) |
            Q(worker__LName__icontains=q) |
            Q(worker__LMobile__icontains=q)
        )

    if start_date:
        attendance_qs = attendance_qs.filter(date__gte=start_date)

    if end_date:
        attendance_qs = attendance_qs.filter(date__lte=end_date)

    paginator = Paginator(attendance_qs, int(page_size))
    page_number = request.GET.get("page")
    attendances = paginator.get_page(page_number)

    context = {
        "attendances": attendances,
        "q": q,
        "start_date": start_date,
        "end_date": end_date,
        "page_sizes": [10, 25, 50],  # required by the template
    }

    return render(request, "worker/attendance/worker_attendance_list.html", context)


def lock_attendance_today(request):
    """
    Locks all attendance records for today, preventing further edits.
    Only supervisors should access this view.
    """
    today = timezone.localdate()
    
    # Update all today's attendance records
    Worker_Attendance.objects.filter(date=today).update(locked=True)
    
    messages.success(request, f"Attendance for {today} is now locked.")
    return redirect("worker:add_worker_attendance")



@login_required
def worker_attendance_search_list(request):
    """
    Show per-worker attendance summary:
    Worker ID, Name, Total Days Present, and Daily Salary
    """
    user_profile = request.user.profile
    user_com_id = user_profile.com_id

    # Filters from GET params
    q = request.GET.get('q')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    page_size = request.GET.get('page_size') or 10

    # Base queryset grouped by worker
    attendance_qs = (
        Worker_Attendance.objects
        .filter(com_id=user_com_id,present=True,bill_status='UnPaid')
        .select_related("worker")
        .values("worker")  # group by worker object
        .annotate(
            days_present=Count("id", filter=Q(present=True)),  # count only present days
            total_salary=Sum("daily_salary", filter=Q(present=True)),  # total salary for present days
            avg_salary=Avg("daily_salary", filter=Q(present=True)),    # average daily salary
            worker__LLordID=F("worker__LLordID"),
            worker__date=F("date"),
            worker__FName=F("worker__FName"),
            worker__LName=F("worker__LName"),
            worker__photo=F("worker__photo"),
            worker__daily_salary=F("daily_salary"),
            worker__bill_status=F("bill_status"),
        )
    )

    # Apply search filter (worker ID, first name, last name)
    if q:
        attendance_qs = attendance_qs.filter(
            Q(worker__LLordID__icontains=q) |
            Q(worker__FName__icontains=q) |
            Q(worker__LName__icontains=q)
        )

    # Apply date range filter
    if start_date:
        attendance_qs = attendance_qs.filter(date__gte=start_date)
    if end_date:
        attendance_qs = attendance_qs.filter(date__lte=end_date)

    # Totals
    total_days_present = attendance_qs.aggregate(total=Sum('days_present'))['total'] or 0
    
    # total_workers_present = (attendance_qs
    # .filter(days_present__gt=0)
    # .values('worker__LLordID')
    # .annotate(total_workers_present=Count('id'))
    #  )
    
    total_workers_present = attendance_qs.filter(days_present__gt=0).count()
    
    total_salary_paid = attendance_qs.aggregate(total=Sum('total_salary'))['total'] or 0

    # Pagination
    attendance_qs = attendance_qs.order_by("worker__LLordID")  # বা '-worker__date'
    paginator = Paginator(attendance_qs, int(page_size))
    page_number = request.GET.get("page")
    workers_summary = paginator.get_page(page_number)

    context = {
        "workers_summary": workers_summary,
        "total_workers_present": total_workers_present,
        "total_days_present": total_days_present,
        "total_salary_paid": total_salary_paid,        
        "q": q,
        "start_date": start_date,
        "end_date": end_date,
        "page_sizes": [10, 25, 50],
    }

    return render(request, "worker/attendance/worker_attendance_search_list.html", context)


# def woker_attendance_update(request):
#     return render(request, 'worker/attendence/worker_attendance_update.html')


from django.contrib import messages



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from account.models import Landlord, Category, UserProfile
from account.forms import LandlordForm
from  account.views import generate_LLordID  # Assuming you have a helper for ID generation

@login_required
def worker_list(request):
    """
    List all workers (category=6).
    """
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com_id = user_profile.com_id
    user_b_id = user_profile.blockid

    workers = Landlord.objects.filter(category_id=6,                                      
                                      com_id=user_com_id,
                                      b_id=user_b_id,                                      
                                      ).order_by("LName")

    context = {
        'workers': workers,
        'title': 'Worker List',
    }
    return render(request, 'worker/attendance/worker_list.html', context)

@login_required
def add_worker(request):
    """
    Add a new worker (category=6) only.
    """
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com_id = user_profile.com_id
    user_b_id = user_profile.blockid
    
    if not user_b_id:
        return render(request, 'account/landlord/error.html', {
            'message': 'Block ID not set for your profile.'
        })

    # Pre-select worker category
    worker_category = get_object_or_404(Category, catagory_id='FWL', com_id=user_com_id)  # Assuming 'FWL' is the code for worker category

    if request.method == 'POST':
            form = LandlordForm(request.POST, request.FILES, user=request.user)
            if form.is_valid():
                landlord = form.save(commit=False)
                landlord.category = worker_category
                landlord.status = "ON"                 
                cat_id = worker_category.catagory_id
                landlord.LLordID = generate_LLordID(user_com_id, user_b_id, cat_id)

                landlord.com_id = user_com_id
                landlord.b_id = user_b_id
                landlord.save()

                return redirect('worker:worker_list')
            else:
                print(form.errors)  # 👈 ADD THIS
    else:
        form = LandlordForm(user=request.user)
        form.fields['category'].initial = worker_category
        form.fields['category'].widget.attrs['readonly'] = True  # Prevent change

    context = {
        'form': form,
        'title': 'Add Worker',
    }
    return render(request, 'worker/attendance/add_worker.html', context)

def edit_worker(request, pk):
    worker = get_object_or_404(Landlord, pk=pk)
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com_id = user_profile.com_id
    user_b_id = user_profile.blockid.b_id

    if request.method == 'POST':
        
        form = LandlordForm(request.POST, request.FILES, instance=worker)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.com_id = worker.com_id  # preserve existing company
            obj.b_id = worker.b_id  # preserve existing block
                        
            obj.save()
            messages.success(request, 'Worker updated successfully.')
            return redirect('worker:worker_list')
    else:
        form = LandlordForm(instance=worker)

    return render(request, 'worker/attendance/edit_worker.html', {
        'form': form,
        'worker': worker,
    })
        

def delete_worker(request, pk):
    """
    Delete a worker.
    """
    worker = get_object_or_404(Landlord, pk=pk)
    worker.delete()
    messages.success(request, 'Worker deleted successfully.')
    return redirect('worker:worker_list')  # change to your worker list URL 


from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils.dateparse import parse_date
from django.http import JsonResponse
from django.db.models import Count, Sum, F, Q, Case, When, Value, CharField, Max
from .models import Worker_Attendance
import json


def mark_attendance_paid(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_b_id = user_profile.blockid.b_id    

    if request.method == "POST":
        try:
            if request.content_type and "application/json" in request.content_type:
                data = json.loads(request.body)
                worker_id = data.get("worker") 
                
                if not worker_id:
                    return JsonResponse({"status": "error", "message": "Worker ID missing."})

                # --- Proper queryset for single worker ---
                updated_count = Worker_Attendance.objects.filter(
                    worker_id=worker_id,
                    com_id=user_com_id,
                    present=True,
                    bill_status__iexact="UnPaid",
                    locked=False  # optional: remove if you want to mark locked entries
                ).update(bill_status="Paid")

                if updated_count:
                    return JsonResponse({
                        "status": "success",
                        "message": f"Worker ID {worker_id} marked as Paid."
                    })
                else:
                    return JsonResponse({
                        "status": "error",
                        "message": f"No unpaid attendance found for Worker ID {worker_id}."
                    })


            # FormData (date range)
            else:
                startdate = request.POST.get("startdate")
                enddate = request.POST.get("enddate")

                start_date = parse_date(startdate)
                end_date = parse_date(enddate)

                
                if not start_date or not end_date:
                    return JsonResponse({
                        "status": "error",
                        "message": "Invalid date format."
                    })

                if start_date > end_date:
                    return JsonResponse({
                        "status": "error",
                        "message": "Start date cannot be after end date."
                    })

                # Build queryset
                qs = Worker_Attendance.objects.filter(
                    date__range=(start_date, end_date),
                    com_id=user_com_id,
                    present=True,
                    bill_status__iexact="UnPaid",
                    
                )

                count = qs.count()
                print(f"Matching attendance records: {count}")  # Debug

                if count == 0:
                    return JsonResponse({
                        "status": "error",
                        "message": "No unpaid attendance found for selected date range."
                    })

                updated_count = qs.update(bill_status="Paid")

                return JsonResponse({
                    "status": "success",
                    "message": f"{updated_count} attendance record(s) marked as Paid."
                })  

        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})

    
    # --- GET for page display ---
    attendance_qs = (
        Worker_Attendance.objects
        .filter(com_id=user_com_id, present=True, bill_status="UnPaid")
        .select_related("worker")
        .values(
            "worker",
            "worker__LLordID",
            "worker__FName",
            "worker__LName",
            "worker__photo",
        )
        .annotate(
            days_present=Count("id", filter=Q(present=True)),
            total_salary=Sum("daily_salary", filter=Q(present=True)),
            bill_status=Case(
                When(bill_status="UnPaid", then=Value("UnPaid")),
                default=Value("Paid"),
                output_field=CharField()
            ),
            latest_date=Max("date")
        )
    )

    return render(request, "worker/attendance/mark_paid_form.html", {
        "attendance_qs": attendance_qs
    })
    

        
# views.py
import json
from django.http import JsonResponse
from account.models import Landlord

def update_worker_status(request, id):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            new_status = data.get("status")

            worker = Landlord.objects.get(LLordID=id)
            worker.status = new_status
            worker.save()

            return JsonResponse({"success": True})

        except Landlord.DoesNotExist:
            return JsonResponse({"success": False, "error": "Worker not found"})

    return JsonResponse({"success": False})


import json
from django.shortcuts import render
from django.http import JsonResponse
from django.db.models import Max, Count, Avg, Q, Sum
from django.core.paginator import Paginator
from datetime import timedelta
from .models import Worker_Attendance


def last_7days_unpaid_attendance(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_b_id = user_profile.blockid

    # -------------------------------
    # POST: Mark Paid via AJAX
    # -------------------------------
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            days = int(data.get("days", 1))
            if days < 1:
                days = 1
            worker_id = data.get("worker_id")  # single worker optional
        except (ValueError, TypeError):
            return JsonResponse({"status": "error", "message": "Invalid data"})

        latest_date = Worker_Attendance.objects.filter(
            bill_status__iexact="UnPaid",
            com_id=user_com_id,
            block=user_b_id
        ).aggregate(Max("date"))["date__max"]

        if not latest_date:
            return JsonResponse({"status": "error", "message": "No unpaid records found"})

        start_date = latest_date - timedelta(days=days - 1)

        queryset = Worker_Attendance.objects.filter(
            date__range=(start_date, latest_date),
            bill_status__iexact="UnPaid",
            com_id=user_com_id,
            block=user_b_id,
            present=True
        )

        if worker_id:  # filter single worker only
            queryset = queryset.filter(worker__LLordID=worker_id)

        summary = queryset.aggregate(
            total_deducted=Sum('daily_salary'),
            count=Count('id')
        )

        count = summary['count'] or 0
        total_deducted = summary['total_deducted'] or 0

        if count == 0:
            return JsonResponse({"status": "error", "message": "No unpaid records found."})

        queryset.update(bill_status="Paid")

        return JsonResponse({
            "status": "success",
            "message": f"{count} attendance record{'s' if count>1 else ''} marked as Paid successfully.",
            "updated_count": count,
            "deducted_amount": float(total_deducted)
        })

    # -------------------------------
    # GET: Show Data
    # -------------------------------
    search_query = request.GET.get('search', '').strip()
    try:
        days = max(1, int(request.GET.get('days', 7)))
    except (ValueError, TypeError):
        days = 7

    latest_date = Worker_Attendance.objects.filter(
        bill_status__iexact="UnPaid",
        com_id=user_com_id,
        block=user_b_id
    ).aggregate(Max("date"))["date__max"]

    start_date = None
    unpaid_attendance = []
    unpaid_count = 0
    total_workers = 0
    total_present_days = 0
    total_unpaid_days = 0
    total_amount = 0
    page_obj = None

    if latest_date:
        start_date = latest_date - timedelta(days=days - 1)
        queryset = Worker_Attendance.objects.filter(
            date__range=(start_date, latest_date),
            bill_status__iexact="UnPaid",
            com_id=user_com_id,
            block=user_b_id,
            present=True
        )

        if search_query:
            queryset = queryset.filter(
                Q(worker__LLordID__icontains=search_query) |
                Q(worker__FName__icontains=search_query) |
                Q(worker__LName__icontains=search_query)
            )

        unpaid_attendance = queryset
        unpaid_count = queryset.count()
        total_unpaid_days = unpaid_count
        total_amount = queryset.aggregate(total=Sum('daily_salary'))['total'] or 0

        total_workers = Worker_Attendance.objects.filter(
            date__range=(start_date, latest_date),
            com_id=user_com_id,
            block=user_b_id
        ).values('worker').distinct().count()

        total_present_days = Worker_Attendance.objects.filter(
            date__range=(start_date, latest_date),
            com_id=user_com_id,
            block=user_b_id,
            present=True
        ).count()

        # Summary per worker
        summary_queryset = queryset.values(
            'worker__LLordID',
            'worker__FName',
            'worker__LName',
        ).annotate(
            avg_daily_salary=Avg('daily_salary'),
            total_working_days=Count('id'),
        ).order_by('worker__LLordID')

        for att in summary_queryset:
            att['total_bill'] = att['avg_daily_salary'] * att['total_working_days']
            att['status'] = "UnPaid"

        paginator = Paginator(summary_queryset, 10)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)

    context = {
        'start_date': start_date,
        'latest_date': latest_date,
        'days': days,
        'unpaid_attendance': unpaid_attendance,
        'unpaid_count': unpaid_count,
        'total_workers': total_workers,
        'total_present_days': total_present_days,
        'total_unpaid_days': total_unpaid_days,
        'total_amount': total_amount,
        'unpaid_attendance_summary': page_obj,
        'search_query': search_query,
    }

    return render(request, "worker/attendance/last_7days_unpaid_attendance.html", context)


from django.shortcuts import render
from django.http import HttpResponse
from django.db.models import Q
from datetime import timedelta
from django.utils import timezone

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import pagesizes

from .models import Worker_Attendance  # Change to your model name


def worker_attendance_list(request):
    search_query = request.GET.get('search', '')
    days = request.GET.get('days', '')
    generate_pdf = request.GET.get('pdf')

    workers = Worker_Attendance.objects.all()

    # 🔎 Search Filter
    if search_query:
        workers = workers.filter(
            Q(worker_id__icontains=search_query) |
            Q(name__icontains=search_query)
        )

    # 📅 Days Filter (example: joined in last X days)
    if days:
        try:
            days = int(days)
            date_limit = timezone.now() - timedelta(days=days)
            workers = workers.filter(rtime__gte=date_limit)
        except ValueError:
            pass

    # 🧾 Generate PDF
    if generate_pdf:
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="workers.pdf"'

        doc = SimpleDocTemplate(response, pagesize=pagesizes.A4)
        elements = []

        styles = getSampleStyleSheet()
        elements.append(Paragraph("Worker Attendance Report", styles['Heading1']))
        elements.append(Spacer(1, 12))

        # Table Data
        data = [['Worker ID', 'Name', 'Phone', 'Join Date']]

        for worker in workers:
            data.append([
                worker.worker_id,
                worker.name,
                worker.phone,
                worker.created_at.strftime("%Y-%m-%d"),
            ])
            
        paginator = Paginator(workers, 10)  # প্রতি page এ 10টা data
        page_number = request.GET.get('page')
        workers = paginator.get_page(page_number)
        
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))

        elements.append(table)
        doc.build(elements)

        return response

    # Normal Page Load
    context = {
        'workers': workers,
        'search_query': search_query,
        'days': days,
    }

    return render(request, 'worker/attendance/worker_doc_list.html', context)