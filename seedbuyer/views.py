from gettext import translation
import profile

from django.forms import FloatField
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_POST


from account.models import BasicExpanseOffice, CommonExpense, Landlord, UserProfile, Category
from seed_growers.models import CgBill, SeedProductionInfo
from shareholder.models import BussinessShareInvest  # Make sure Category exists
from django.db.models import Q

@login_required
def seed_buyer_company_list(request):
    # Get logged-in user's profile & company id safely
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    com_id = getattr(user_profile, 'com_id', None)

    # Base queryset
    if not com_id:
        seed_buyers_qs = Landlord.objects.none()
    else:
        seed_buyers_qs = Landlord.objects.filter(
            com_id=com_id,
            catagory_id=3,   # ✅ Seed Buyer Company
            status='ON'
        ).order_by('LLordID')

    # Search
    search_query = request.GET.get('q', '').strip()
    if search_query:
        seed_buyers_qs = seed_buyers_qs.filter(
        Q(LName__icontains=search_query) |
        Q(LLordID__icontains=search_query) |
        Q(Address__icontains=search_query) |
        Q(LMobile__icontains=search_query) |
        Q(FName__icontains=search_query)
    )

    # Pagination
    paginator = Paginator(seed_buyers_qs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'seed_buyers': page_obj,
        'search': search_query,
    }

    return render(request, 'seedbuyer/about/sbc_list.html', context)


from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

@login_required
@require_POST
def sbc_edit_ajax(request):
    """
    AJAX view to edit a Seed Buyer Company
    """

    llord_id = request.POST.get('LLordID')
    lname = request.POST.get('LName', '').strip()
    fname = request.POST.get('FName', '').strip()
    address = request.POST.get('Address', '').strip()
    lmobile = request.POST.get('LMobile', '').strip()
    catagory_id = request.POST.get('catagory_id')

    # Validate required ID
    if not llord_id:
        return JsonResponse({'success': False, 'error': 'LLordID missing.'}, status=400)

    # Optional: basic validation
    if not lname:
        return JsonResponse({'success': False, 'error': 'Name is required.'}, status=400)

    # Get object safely
    grower = get_object_or_404(Landlord, LLordID=llord_id)

    # Update fields
    grower.LName = lname
    grower.FName = fname
    grower.Address = address
    grower.LMobile = lmobile

    # Update category safely
    if catagory_id:
        try:
            grower.catagory = Category.objects.get(id=catagory_id)
        except (Category.DoesNotExist, ValueError):
            return JsonResponse({'success': False, 'error': 'Invalid category.'}, status=400)
    else:
        grower.catagory = None

    # Save with error handling
    try:
        grower.save()
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

    # Response
    data = {
        'success': True,
        'updated_grower': {
            'LLordID': grower.LLordID,
            'LName': grower.LName,
            'FName': grower.FName,
            'Address': grower.Address,
            'LMobile': grower.LMobile,
            'catagory_id': grower.catagory.id if grower.catagory else '',
            'category_name': grower.catagory.name if grower.catagory else '-'
        }
    }

    return JsonResponse(data)


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from account.models import  UserProfile
from seedbuyer.forms import SBCBillForm
from seedbuyer.models import SBCBill


# =========================
# Helper: get logged-in user's com_id
# =========================
def get_user_com_id(user):
    user_profile, created = UserProfile.objects.get_or_create(user=user)
    return getattr(user_profile, 'com_id', None)


# =========================
# Bill Date Search
# =========================

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import (
    Q,
    Sum,
    Window,
    F,
    Value,
    DecimalField,
)
from django.db.models.functions import Coalesce


@login_required
def bill_date_search(request):

    # =========================
    # Company / Year
    # =========================
    com_id = get_user_com_id(request.user)
    byear = request.user.profile.byear

    # =========================
    # Base Query
    # =========================
    bills = SBCBill.objects.filter(
        com_id=com_id,
        byear=byear
    ).select_related(
        'cc_ID'
    ).order_by(
        'bill_date',
        'bill_no'
    )

    # =========================
    # Filters
    # =========================
    start_date = request.GET.get(
        'start_date',
        ''
    ).strip()

    end_date = request.GET.get(
        'end_date',
        ''
    ).strip()

    search = request.GET.get(
        'search',
        ''
    ).strip()

    # =========================
    # Date Filter
    # =========================
    if start_date and end_date:

        bills = bills.filter(
            bill_date__range=[
                start_date,
                end_date
            ]
        )

    elif start_date:

        bills = bills.filter(
            bill_date__gte=start_date
        )

    elif end_date:

        bills = bills.filter(
            bill_date__lte=end_date
        )

    # =========================
    # Search Filter
    # =========================
    if search:

        bills = bills.filter(
            Q(bill_no__icontains=search) |
            Q(cc_ID__LName__icontains=search) |
            Q(cc_ID__LLordID__icontains=search)
        )

    # =========================
    # Decimal Field
    # =========================
    decimal_field = DecimalField(
        max_digits=20,
        decimal_places=2
    )

    # =========================
    # Cumulative Credit
    # =========================
    bills = bills.annotate(

        credit_bill_cumilative_sum=Window(

            expression=Sum(

                Coalesce(
                    F('credit_bill'),
                    Value(
                        0,
                        output_field=decimal_field
                    ),
                    output_field=decimal_field
                )

            ),

            order_by=[
                
                F('bill_no').asc(),
                # F('bill_date').asc(),
            ]

        )

    )

    # =========================
    # Totals
    # =========================
    totals = bills.aggregate(

        total_debt=Sum('debt_bill'),

        total_credit=Sum('credit_bill')

    )

    total_debt = totals['total_debt'] or 0

    total_credit = totals['total_credit'] or 0

    # =========================
    # Balance Due
    # =========================
    dues = total_debt - total_credit

    # =========================
    # Cumulative Credit Total
    # =========================
    cumulative_credit = total_credit

    # =========================
    # Page Size
    # =========================
    page_size_options = [
        5,
        10,
        25,
        50,
        100,
        250,
        500,
    ]

    page_size = request.GET.get(
        'page_size',
        '25'
    )

    try:

        page_size = int(page_size)

    except (
        ValueError,
        TypeError
    ):

        page_size = 25

    if page_size not in page_size_options:

        page_size = 25

    # =========================
    # Pagination
    # =========================
    paginator = Paginator(
        bills,
        page_size
    )

    page_number = request.GET.get(
        'page'
    )

    bills = paginator.get_page(
        page_number
    )

    # =========================
    # Context
    # =========================
    context = {

        'bills': bills,

        'start_date': start_date,

        'end_date': end_date,

        'search': search,

        'totals': totals,

        'total_debt': total_debt,

        'total_credit': total_credit,

        'dues': dues,

        'cumulative_credit': cumulative_credit,

        'page_size': page_size,

        'page_size_options': page_size_options,

    }

    return render(
        request,
        "seedbuyer/bill/bill_date_search.html",
        context
    )
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import (
    Q,
    F,
    Sum,
    Value,
    DecimalField,
    Window,
)
from django.db.models.functions import Coalesce
from django.shortcuts import render

from .models import SBCBill, Landlord, Byear

from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import (
    Q,
    F,
    Sum,
    Value,
    DecimalField,
    Window,
)
from django.db.models.functions import Coalesce
from django.shortcuts import render


@login_required
def sbc_bill_list(request):

    # =====================================================
    # Company / Current Business Year
    # =====================================================

    user_com_id = get_user_com_id(request.user)
    current_byear = request.user.profile.byear

    decimal_field = DecimalField(
        max_digits=18,
        decimal_places=2
    )

    zero_decimal = Value(
        Decimal('0.00'),
        output_field=decimal_field
    )

    # =====================================================
    # Base QuerySet
    # =====================================================

    bills = (
        SBCBill.objects
        .select_related(
            'cc_ID',
            'cc_ID__b_id',
            'cc_ID__catagory',
            'entryperson',
            'byear',
            'com_id',
        )
        .filter(
            com_id_id=user_com_id,
            byear=current_byear,
        )
    )

    # =====================================================
    # Search
    # =====================================================

    search = request.GET.get('search', '').strip()

    if search:
        bills = bills.filter(
            Q(bill_no__icontains=search)
            | Q(cc_ID__LLordID__icontains=search)
            | Q(cc_ID__FName__icontains=search)
            | Q(cc_ID__LName__icontains=search)
            | Q(cc_ID__LMobile__icontains=search)
            | Q(Descr__icontains=search)
        )

    # =====================================================
    # Bill Year Filter
    # =====================================================

    byear_id = request.GET.get('byear', '').strip()

    if byear_id:
        bills = bills.filter(
            byear_id=byear_id
        )

    # =====================================================
    # Landlord / CC Filter
    # =====================================================

    landlord_id = request.GET.get('landlord', '').strip()

    if landlord_id:
        bills = bills.filter(
            cc_ID_id=landlord_id
        )

    # =====================================================
    # SMS Status
    # =====================================================

    sms_status = request.GET.get('sms_status', '').strip()

    if sms_status:
        bills = bills.filter(
            sms_status=sms_status
        )

    # =====================================================
    # Date From
    # =====================================================

    date_from = request.GET.get('date_from', '').strip()

    if date_from:
        bills = bills.filter(
            bill_date__gte=date_from
        )

    # =====================================================
    # Date To
    # =====================================================

    date_to = request.GET.get('date_to', '').strip()

    if date_to:
        bills = bills.filter(
            bill_date__lte=date_to
        )

    # =====================================================
    # Totals
    #
    # Calculate totals BEFORE adding Window annotation/order
    # =====================================================

    totals = bills.aggregate(
        total_debt=Coalesce(
            Sum('debt_bill'),
            zero_decimal,
            output_field=decimal_field
        ),
        total_credit=Coalesce(
            Sum('credit_bill'),
            zero_decimal,
            output_field=decimal_field
        ),
    )

    total_debt = totals['total_debt']
    total_credit = totals['total_credit']

    dues = total_debt - total_credit

    cumulative_credit = total_credit

    # =====================================================
    # Sort
    # =====================================================

    sort = request.GET.get(
        'sort',
        '-bill_date'
    ).strip()

    allowed_sort = [
        'bill_no',
        '-bill_no',

        'bill_date',
        '-bill_date',

        'debt_bill',
        '-debt_bill',

        'credit_bill',
        '-credit_bill',

        'rtime',
        '-rtime',

        'sms_status',
        '-sms_status',
    ]

    if sort not in allowed_sort:
        sort = '-bill_date'

    # =====================================================
    # Cumulative Credit
    #
    # IMPORTANT:
    # Window annotation must be added before Paginator.
    #
    # This calculates cumulative credit across ALL filtered
    # records, not only the records visible on the current page.
    # =====================================================

    bills = bills.annotate(
        credit_bill_cumilative_sum=Window(
            expression=Sum(
                Coalesce(
                    F('credit_bill'),
                    zero_decimal,
                    output_field=decimal_field
                )
            ),
            order_by=[
                F('bill_date').asc(),
                F('bill_no').asc(),
            ],
        )
    )

    # =====================================================
    # Final Ordering
    # =====================================================

    bills = bills.order_by(sort)

    # =====================================================
    # Rows Per Page
    # =====================================================

    rows_per_page = [
        10,
        20,
        50,
        100,
        250,
        500,
    ]

    try:
        per_page = int(
            request.GET.get(
                'per_page',
                20
            )
        )
    except (TypeError, ValueError):
        per_page = 20

    if per_page not in rows_per_page:
        per_page = 20

    # =====================================================
    # Pagination
    # =====================================================

    paginator = Paginator(
        bills,
        per_page
    )

    page_number = request.GET.get(
        'page',
        1
    )

    page_obj = paginator.get_page(
        page_number
    )

    # =====================================================
    # Filter Dropdown Data
    # =====================================================

    byears = (
        Byear.objects
        .filter(
            com_id_id=user_com_id
        )
        .order_by('-byear')
    )

    landlords = (
        Landlord.objects
        .filter(
            com_id_id=user_com_id,
            catagory_id=3
        )
        .order_by(
            'FName',
            'LName'
        )
    )

    # =====================================================
    # Context
    # =====================================================

    context = {

        # Use page_obj for the table
        'bills': page_obj,

        'page_obj': page_obj,

        # Dropdowns
        'byears': byears,
        'landlords': landlords,

        # Pagination
        'per_page': per_page,
        'rows_per_page': rows_per_page,

        # Filters
        'search': search,
        'selected_byear': byear_id,
        'selected_landlord': landlord_id,
        'selected_sms_status': sms_status,
        'date_from': date_from,
        'date_to': date_to,

        # Sorting
        'selected_sort': sort,

        # Totals
        'cumulative_credit': cumulative_credit,
        'total_debt': total_debt,
        'total_credit': total_credit,
        'dues': dues,
    }

    return render(
        request,
        'seedbuyer/bill/bill_list.html',
        context
    )


# =========================
# Bill List
# =========================
# @login_required
# def sbc_bill_list(request):
#     com_id = get_user_com_id(request.user)
#     byear = request.user.profile.byear
#     bills = SBCBill.objects.filter(com_id=com_id, byear=byear).order_by('-bill_date')
#     return render(request, 'seedbuyer/bill/bill_list.html', {'bills': bills})

# views.py
from .services import send_mail_async

def resend_notification(request, bill_no):
    bill = get_object_or_404(SBCBill, pk=bill_no)
    send_mail_async(
        subject=f"[SBCBill] Manual resend – {bill.bill_no}",
        body=f"Manually resent for {bill.bill_no}",
    )
    return redirect("seedbuyer:sbcbill_list")

import matplotlib.pyplot as plt
import io
import base64
from django.db.models import Sum, Count
from django.shortcuts import render
from django.utils import timezone
from datetime import datetime, timedelta
from .models import SBCBill, Landlord, Byear
from .forms import BillAnalysisForm

def bill_analysis_with_filter(request):
    form = BillAnalysisForm(request.GET or None)
    
    # ডিফল্ট কোয়েরিসেট
    bills = SBCBill.objects.all()
    
    # ফিল্টার অ্যাপ্লাই
    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        landlord = form.cleaned_data.get('landlord')
        byear = form.cleaned_data.get('byear')
        
        if start_date:
            bills = bills.filter(bill_date__gte=start_date)
        if end_date:
            bills = bills.filter(bill_date__lte=end_date)
        if landlord:
            bills = bills.filter(cc_ID=landlord)
        if byear:
            bills = bills.filter(byear=byear)
    
    # বেসিক অ্যানালাইসিস
    total_debt = bills.aggregate(Sum('debt_bill'))['debt_bill__sum'] or 0
    total_credit = bills.aggregate(Sum('credit_bill'))['credit_bill__sum'] or 0
    total_bills = bills.count()
    net_amount = total_debt - total_credit
    
    # চার্ট টাইপ নির্বাচন
    chart_type = request.GET.get('chart_type', 'line')
    
    # === গ্রাফ/চার্ট তৈরি ===
    chart_image = None
    
    if chart_type in ['line', 'bar']:
        # মাসভিত্তিক ডেটা (লাইন/বার চার্টের জন্য)
        monthly_data = get_monthly_data(bills)
        chart_image = create_monthly_chart(monthly_data, chart_type)
    
    elif chart_type == 'pie':
        # পাই চার্টের জন্য ডেটা
        pie_data = {
            'ডেবিট': float(total_debt),
            'ক্রেডিট': float(total_credit)
        }
        chart_image = create_pie_chart(pie_data)
    
    # ল্যান্ডলর্ড ভিত্তিক বিশ্লেষণ (সব সময়)
    landlord_analysis = bills.values('cc_ID__name', 'cc_ID__id').annotate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
        bill_count=Count('bill_no')
    ).order_by('-total_debt')
    
    context = {
        'form': form,
        'chart_image': chart_image,
        'chart_type': chart_type,
        'total_debt': total_debt,
        'total_credit': total_credit,
        'total_bills': total_bills,
        'net_amount': net_amount,
        'landlord_analysis': landlord_analysis,
        'filter_active': any(request.GET.values()),
    }
    
    return render(request, 'bill_analysis_filter.html', context)

# === হেল্পার ফাংশন ===

def get_monthly_data(bills):
    """মাসভিত্তিক ডেবিট ও ক্রেডিট ডেটা সংগ্রহ"""
    monthly_data = []
    current_year = timezone.now().year
    
    for month in range(1, 13):
        month_start = datetime(current_year, month, 1)
        if month == 12:
            month_end = datetime(current_year, 12, 31, 23, 59, 59)
        else:
            month_end = datetime(current_year, month + 1, 1) - timedelta(days=1)
        
        month_bills = bills.filter(
            bill_date__gte=month_start,
            bill_date__lte=month_end
        ).aggregate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill')
        )
        
        monthly_data.append({
            'month': f'{month_start.strftime("%B")}',  # মাসের নাম
            'debt': float(month_bills['total_debt'] or 0),
            'credit': float(month_bills['total_credit'] or 0)
        })
    
    return monthly_data

def create_monthly_chart(monthly_data, chart_type='line'):
    """লাইন বা বার চার্ট তৈরি"""
    months = [d['month'] for d in monthly_data]
    debts = [d['debt'] for d in monthly_data]
    credits = [d['credit'] for d in monthly_data]
    
    plt.figure(figsize=(12, 6))
    
    if chart_type == 'line':
        plt.plot(months, debts, marker='o', label='ডেবিট (প্রাপ্য)', 
                color='red', linewidth=2, markersize=8)
        plt.plot(months, credits, marker='s', label='ক্রেডিট (দেয়)', 
                color='green', linewidth=2, markersize=8)
    else:  # বার চার্ট
        x = range(len(months))
        width = 0.35
        plt.bar([i - width/2 for i in x], debts, width, label='ডেবিট', 
                color='red', alpha=0.7)
        plt.bar([i + width/2 for i in x], credits, width, label='ক্রেডিট', 
                color='green', alpha=0.7)
        plt.xticks(x, months, rotation=45)
    
    plt.xlabel('মাস')
    plt.ylabel('টাকা')
    plt.title(f'মাসভিত্তিক বিল বিশ্লেষণ - {chart_type.upper()}')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    return save_chart_to_base64()

def create_pie_chart(data):
    """পাই চার্ট তৈরি"""
    plt.figure(figsize=(8, 8))
    
    labels = list(data.keys())
    values = list(data.values())
    colors = ['#ff6b6b', '#51cf66']  # লাল ও সবুজ
    
    # শুধুমাত্র শূন্য নয় এমন ডেটা দেখান
    non_zero_data = [(l, v) for l, v in zip(labels, values) if v > 0]
    
    if non_zero_data:
        labels, values = zip(*non_zero_data)
        plt.pie(values, labels=labels, colors=colors[:len(labels)], 
                autopct='%1.1f%%', startangle=90, explode=[0.05]*len(labels))
        plt.title('ডেবিট ও ক্রেডিটের অনুপাত')
    else:
        plt.text(0.5, 0.5, 'কোন ডেটা নেই', ha='center', va='center')
    
    plt.axis('equal')
    plt.tight_layout()
    
    return save_chart_to_base64()

def save_chart_to_base64():
    """চার্টকে base64 এ কনভার্ট"""
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', dpi=100)
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode()
    buffer.close()
    plt.close()
    return image_base64
# =========================
# Bill Create
# =========================
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .forms import SBCBillForm
from .models import SBCBill
from account.models import UserProfile
from django.utils import timezone
from django.db.models import Sum, F, FloatField, ExpressionWrapper
from django.contrib import messages



# Utility function
def get_user_com_profile(user):
    """Return user's profile with com_id, byear, login_emp"""
    profile, created = UserProfile.objects.get_or_create(user=user)
    return profile

@login_required
def sbc_bill_create(request):
    profile = get_user_com_profile(request.user)

    if request.method == 'POST':

        form = SBCBillForm(
            request.POST,
            request.FILES,
            company=profile.com_id
        )

        if form.is_valid():

            bill = form.save(commit=False)

            # Auto fields
            bill.entryperson = profile.login_emp
            bill.byear = form.cleaned_data['byear']
            bill.com_id = profile.com_id
            bill.rtime = timezone.now()

            # print(
            #     f"com_id: {profile.com_id}, "
            #     f"byear: {bill.byear}, "
            #     f"login_emp: {profile.login_emp}"
            # )

            bill.save()

            messages.success(
                request,
                "SBC Bill সফলভাবে সংরক্ষণ করা হয়েছে।"
            )

            return redirect('seedbuyer:sbc_bill_create')

        else:
            print(form.errors)
            messages.error(
                request,
                "ফর্মে ভুল আছে।"
            )

    else:

        form = SBCBillForm(
            company=profile.com_id
        )

    return render(
        request,
        'seedbuyer/bill/bill_form.html',
        {'form': form}
    )




# Edit SBCBill
@login_required
def sbc_bill_edit(request, bill_no):
    profile = get_user_com_profile(request.user)

    bill = get_object_or_404(
        SBCBill,
        bill_no=bill_no,
        com_id=profile.com_id
    )

    if request.method == 'POST':

        form = SBCBillForm(
            request.POST,
            request.FILES,
            instance=bill,
            company=profile.com_id
        )

        if form.is_valid():

            bill = form.save(commit=False)

            bill.com_id = profile.com_id
            bill.entryperson = profile.login_emp

            # Keep selected Business Year from form
            bill.byear = form.cleaned_data['byear']

            bill.save()

            messages.success(
                request,
                "SBC Bill সফলভাবে Update করা হয়েছে।"
            )

            return redirect('seedbuyer:sbc_bill_list')

    else:

        form = SBCBillForm(
            instance=bill,
            company=profile.com_id
        )

    return render(
        request,
        'seedbuyer/bill/bill_form.html',
        {'form': form}
    )


    
from django.db.models import (
    Sum, F, FloatField, ExpressionWrapper,
    Count, Case, When, Value
)
from decimal import Decimal

def sbc_total_bill(request):
    com_id = get_user_com_id(request.user)
    byear = request.user.profile.byear
    bills = SBCBill.objects.filter(
        cc_ID__catagory_id=3,
        com_id=com_id,
        byear=byear,
    )

    # Group by Landlord
    landlord_totals = (
        bills
        .values('cc_ID', 'cc_ID__LName')
        .annotate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),

            total_due=ExpressionWrapper(
                Sum('debt_bill') - Sum('credit_bill'),
                output_field=FloatField()
            ),

            credit_bill_percentage=Case(
                When(
                    total_debt__gt=0,
                    then=ExpressionWrapper(
                        Sum('credit_bill') * 100.0 / Sum('debt_bill'),
                        output_field=FloatField()
                    )
                ),
                default=Value(0.0),
                output_field=FloatField()
            ),

            bill_count=Count('bill_no'),
        )
        .order_by('cc_ID__LName')
    )

    # Grand totals (ONLY ONCE)
    grand_totals = bills.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
    )

    # Grand total due
    grand_total_due = (
        (grand_totals['total_debt'] or 0)
        - (grand_totals['total_credit'] or 0)
    )

    # Grand credit percentage
    if grand_totals['total_debt']:
        grand_totals['credit_percentage'] = (
            grand_totals['total_credit'] * Decimal('100.0')
            / grand_totals['total_debt']
        )
    else:
        grand_totals['credit_percentage'] = Decimal('0.0')

    context = {
        'landlord_totals': landlord_totals,
        'grand_totals': grand_totals,
        'grand_total_due': grand_total_due,
    }

    return render(
        request,
        'seedbuyer/bill/sbc_total_bill.html',
        context
    )

from decimal import Decimal

@login_required
def sbc_buyer_bill_detail(request, buyer_id):
    # Get the Landlord object
    buyer = get_object_or_404(Landlord, LLordID=buyer_id)

    com_id = get_user_com_id(request.user)
    byear = getattr(request.user.profile, 'byear', None)

    # Fetch bills as QuerySet
    bills_qs = SBCBill.objects.filter(
        cc_ID__catagory=3,
        com_id=com_id,
        byear=byear,
        cc_ID=buyer
    )  # Ensure ordering

    # Aggregate totals from QuerySet
    grand_totals = bills_qs.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
    )

    grand_total_due = (grand_totals['total_debt'] or 0) - (grand_totals['total_credit'] or 0)
    if grand_totals['total_debt']:
        grand_totals['credit_percentage'] = (grand_totals['total_credit'] * Decimal('100.0') / grand_totals['total_debt'])
    else:
        grand_totals['credit_percentage'] = Decimal('0.0')

    # Get the last bill efficiently as a model instance
    last_bill = bills_qs.last()

    if last_bill:
        # Calculate due and paid_percent for last_bill
        last_bill.due = ((last_bill.debt_bill or Decimal('0.0')) - (last_bill.credit_bill or Decimal('0.0'))) or Decimal('0.0')
        last_bill.bill_date = last_bill.bill_date
        last_bill.credit_bill = last_bill.credit_bill or Decimal('0.0')

        if last_bill.debt_bill:
            last_bill.paid_percent = (last_bill.credit_bill / last_bill.debt_bill) * 100
        else:
            last_bill.paid_percent = 0

        bills = [last_bill]  # only include the last bill in the template
    else:
        bills = []

    context = {
    'buyer': buyer,
    'bills': bills,
    'grand_totals': grand_totals,
    'grand_total_due': grand_total_due,
    'last_bill_date': last_bill.bill_date if last_bill else None,
    'last_bill_due': last_bill.due if last_bill else None,
    'last_bill_credit': last_bill.credit_bill if last_bill else None,
}

    return render(request, 'seedbuyer/bill/bill_detail.html', context)

# =========================
# Bill Delete
# =========================
@login_required
def sbc_bill_delete(request, bill_no):
    com_id = get_user_com_id(request.user)
    bill = get_object_or_404(SBCBill, bill_no=bill_no, com_id=com_id)  # filter by com_id

    if request.method == 'POST':
        bill.delete()
        return redirect('seedbuyer:sbc_bill_list')

    return render(request, 'seedbuyer/bill/bill_confirm_delete.html', {'bill': bill})

# ==============================================
# CSV EXPORT VIEW ⭐ (Your main requirement)
# ==============================================
@login_required
def export_sbc_bill_csv(request):
    """Export SBC bills to CSV file"""
    
    # Get all bills with related data
    bills = SBCBill.objects.select_related(
        'cc_ID', 'entryperson', 'byear', 'com_id'
    ).all().order_by('-bill_date')
    
    # Apply filters if needed (optional)
    from_date = request.GET.get('from_date', '')
    to_date = request.GET.get('to_date', '')
    
    if from_date:
        bills = bills.filter(bill_date__gte=from_date)
    if to_date:
        bills = bills.filter(bill_date__lte=to_date)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="sbc_bills_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write headers (Bengali or English)
    writer.writerow([
        'Bill No',
        'Bill Date',
        'ID',
        'Landlord Name',
        'Landlord Phone',
        'Debit Bill',
        'Credit Bill',
        'Description',
        'Entry Person',
        'Financial Year',
        'Company',
        'SMS Status',
        'Created Time'
    ])
    
    # Write data rows
    for bill in bills:
        writer.writerow([
            bill.bill_no,
            bill.bill_date.strftime('%d-%m-%Y') if bill.bill_date else '',
            bill.cc_ID,
            bill.cc_ID.FName if bill.cc_ID else '',
            bill.cc_ID.LMobile if bill.cc_ID and hasattr(bill.cc_ID, 'LMobile') else '',
            float(bill.debt_bill),
            float(bill.credit_bill),
            bill.Descr or '',
            bill.entryperson.em_Name if bill.entryperson else '',
            bill.byear.byear if bill.byear else '',
            bill.com_id.cname if bill.com_id else '',
            bill.sms_status,
            bill.rtime.strftime('%d-%m-%Y %H:%M:%S') if bill.rtime else ''
        ])
    
    return response

import csv
import io
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.core.paginator import Paginator
from datetime import datetime
from .models import SBCBill, Landlord, Employee_Info, Byear, Company
from django.contrib import messages
from django.utils import timezone


# ==============================================
# BILL DETAIL VIEW
# ==============================================
@login_required
def sbc_bill_detail(request, bill_no):
    """Display single bill details"""
    
    bill = get_object_or_404(
        SBCBill.objects.select_related('cc_ID', 'entryperson', 'byear', 'com_id'),
        bill_no=bill_no
    )
    
    context = {
        'bill': bill,
    }
    
    return render(request, 'seedbuyer/bill/bill_detail.html', context)


# ==============================================
# CSV EXPORT WITH FILTERS (Advanced)
# ==============================================
@login_required
def export_sbc_bill_csv_filtered(request):
    """Export filtered SBC bills to CSV"""
    
    bills = SBCBill.objects.select_related(
        'cc_ID', 'entryperson', 'byear', 'com_id'
    ).all()
    
    # Apply filters from request
    search = request.GET.get('search', '')
    if search:
        bills = bills.filter(
            Q(bill_no__icontains=search) |
            Q(cc_ID__FName__icontains=search)
        )
    
    from_date = request.GET.get('from_date', '')
    if from_date:
        bills = bills.filter(bill_date__gte=from_date)
    
    to_date = request.GET.get('to_date', '')
    if to_date:
        bills = bills.filter(bill_date__lte=to_date)
    
    # Also apply any other filters
    landlord_filter = request.GET.get('landlord', '')
    if landlord_filter:
        bills = bills.filter(cc_ID_id=landlord_filter)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="sbc_bills_filtered_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    writer = csv.writer(response)
    
    # Write headers
    writer.writerow([
        'বিল নম্বর',  # Bengali headers
        'তারিখ',
        'আইডিনং',
        'জমিদারের নাম',
        'ডেবিট',
        'ক্রেডিট',
        'বিবরণ',
        'প্রবেশকারী',
        'অর্থবছর',
        'কোম্পানি',
        'এসএমএস স্ট্যাটাস'
    ])
    
    for bill in bills:
        writer.writerow([
            bill.bill_no,
            bill.bill_date.strftime('%d-%m-%Y'),
            bill.cc_ID if bill.cc_ID else '',
            bill.cc_ID,
            bill.cc_ID.FName if bill.cc_ID and hasattr(bill.cc_ID, 'FName')  else 'No Name',
            float(bill.debt_bill),
            float(bill.credit_bill),
            bill.Descr or '',
            bill.entryperson.em_Name if bill.entryperson else '',
            bill.byear.byear if bill.byear else '',
            bill.com_id.cname if bill.com_id else '',
            bill.sms_status
        ])
    
    return response






#==================================
# Seed Rate Bill
#===================================
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Max, Avg, Sum
from .forms import SBCSeedRateBillForm
from .models import SBCSeedRateBill

# Create bill
def sbc_seed_rate_bill_create(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear 
    user_eid = user_profile.login_emp

    if request.method == 'POST':
        form = SBCSeedRateBillForm(request.POST, request.FILES)
        if form.is_valid():
            bill = form.save(commit=False)
            bill.entryperson = user_eid
            bill.com_id = user_com_id
            bill.byear = user_byear

            # # Auto-generate bill_no
            # if not bill.bill_no:
            #     last_bill = SBCSeedRateBill.objects.aggregate(Max('bill_no'))['bill_no__max']
            # if last_bill:
            #     try:
            #         last_num = int(last_bill.split('-')[-1])
            #     except:
            #         last_num = 0
            #     new_num = last_num + 1
            # else:
            #     new_num = 1

            # # Use IDs or str
            # year = str(bill.byear) if bill.byear else "0000"
            # com_id = str(bill.com_id) if bill.com_id else "COM"
            # bill.bill_no = f"{com_id}-{year}-{new_num:04d}"

            # Calculate seed_bill
            if bill.seed_amount and bill.seed_rate:
                bill.seed_bill = bill.seed_amount * bill.seed_rate

            bill.save()
            messages.success(request, "Seed bill created successfully.")
            return redirect('seedbuyer:sbc_seed_rate_bill_list')
        else:
            print(form.errors)
            messages.error(request, "Form is invalid.")
    else:
        form = SBCSeedRateBillForm()

    return render(request, 'seedbuyer/seedratebill/form.html', {'form': form})

def sbc_seed_rate_bill_update(request, bill_no):
    # Existing bill object
    bill = get_object_or_404(SBCSeedRateBill, bill_no=bill_no)

    if request.method == 'POST':
        form = SBCSeedRateBillForm(request.POST, request.FILES, instance=bill)
        if form.is_valid():
            updated_bill = form.save(commit=False)

            # Auto calculate total bill
            if updated_bill.seed_amount and updated_bill.seed_rate:
                updated_bill.seed_bill = updated_bill.seed_amount * updated_bill.seed_rate

            updated_bill.save()
            messages.success(request, f"Seed Bill {bill_no} updated successfully.")
            return redirect('seedbuyer:sbc_seed_rate_bill_detail', bill_no=bill_no)
        else:
            print(form.errors)
            messages.error(request, "Form is invalid. Please check the fields.")
    else:
        form = SBCSeedRateBillForm(instance=bill)

    context = {
        'form': form,
        'bill': bill,
    }

    return render(request, 'seedbuyer/seedratebill/form.html', context)


# List all bills
def sbc_seed_rate_bill_list(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
    billss = SBCSeedRateBill.objects.filter(
        com_id=user_com_id,
        byear=user_byear
    )
    bills = billss.order_by('-bill_no')  # latest first
    total_seed=billss.aggregate(total_seed=Sum('seed_amount'))['total_seed'] or 0
    total_rate=billss.aggregate(total_rate=Avg('seed_rate'))['total_rate'] or 0
    total_amount=billss.aggregate(total_amount=Sum('seed_bill'))['total_amount'] or 0
    avg_rate= (total_amount / total_seed)  if total_seed > 0 else 0

    context = {
        'bills': bills,        
        'total_seed':total_seed,
        'total_rate':total_rate,
        'total_amount':total_amount,
        'avg_rate':avg_rate,
    }
    return render(request, 'seedbuyer/seedratebill/list.html', context)


# Detail view
def sbc_seed_rate_bill_detail(request, bill_no):
    bill = get_object_or_404(SBCSeedRateBill, bill_no=bill_no)
    return render(request, 'seedbuyer/seedratebill/detail.html', {'bill': bill})


# Delete view
def sbc_seed_rate_bill_delete(request, bill_no):
    bill = get_object_or_404(SBCSeedRateBill, bill_no=bill_no)
    if request.method == 'POST':
        bill.delete()
        messages.success(request, f"Seed Bill {bill_no} deleted successfully.")
        return redirect('seedbuyer:sbc_seed_rate_bill_list')
    return render(request, 'seedbuyer/seedratebill/delete_confirm.html', {'bill': bill})


# Profit from seed sale and buy
from django.db.models import Sum
from django.shortcuts import render

def seed_loss_profit_info(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
   
    
    # Basic Expenses
    total_basic_expenses = BasicExpanseOffice.objects.filter(
        com_id=user_com_id,
        byear=user_byear
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    business_share_investments = BussinessShareInvest.objects.filter(
        landlord__landlord__com_id=user_com_id,byear=user_byear
    ).select_related('landlord')   
    total_interest = business_share_investments.aggregate(total=Sum('total_interest'))['total'] or 0
    total_basic_expenses += total_interest
    
    # Seed Purchase Bills
    billss = SBCSeedRateBill.objects.filter(
        com_id=user_com_id,
        byear=user_byear
    )
    bills = billss.order_by('-bill_no')
    totals = billss.aggregate(
        total_seed=Sum('seed_amount'),
        total_amount=Sum('seed_bill')
    )
    total_seed = totals['total_seed'] or 0
    total_amount = totals['total_amount'] or 0
    avg_rate = total_amount / total_seed if total_seed > 0 else 0

    # Seed Production Inf
    landlords = Landlord.objects.filter(com_id=user_com_id, catagory=4 )
    total_SeedProductionInfo = SeedProductionInfo.objects.filter(
        person__in = landlords,   # FIXED (lowercase landlord)
        byear=user_byear,
    )    
    
    total_info = total_SeedProductionInfo.aggregate(
        total_seed=Sum('quantity'),
        total_price=Sum('total_price')
    )
    total_seed_info = total_info['total_seed'] or 0
    total_price_info = total_info['total_price'] or 0
    total_rate_info = total_price_info / total_seed_info if total_seed_info > 0 else 0
    
    avg_basic_expenses_interest = total_basic_expenses / total_seed_info if total_seed_info > 0 else 0
    
    total_cost = (total_price_info+total_basic_expenses)
    profit_loss = (total_amount - total_cost)
    business_percntage =( profit_loss / total_cost) * 100 if total_cost > 0 else 0
    total_purchase_cost_rate =(total_rate_info + avg_basic_expenses_interest)
    P_L_rate = (avg_rate - total_purchase_cost_rate) if total_purchase_cost_rate > 0 else 0
    unsale_seed = (total_seed_info - total_seed) if total_seed_info > total_seed else 0  
    

    context = {
        'bills': bills,
        'total_seed': total_seed,
        'total_amount': total_amount,
        'avg_rate': avg_rate,
        'total_seed_info': total_seed_info,
        'total_rate_info': total_rate_info,
        'total_price_info': total_price_info,
        'profit_loss': profit_loss,                        
        'total_basic_expenses': total_basic_expenses,
        'business_percntage': business_percntage,
        'avg_basic_expenses_interest': avg_basic_expenses_interest,
        'total_purchase_cost_rate': total_purchase_cost_rate,
        'P_L_rate': P_L_rate,
        'unsale_seed': unsale_seed,


    }
    return render(request, 'seedbuyer/seedratebill/loss_profit_info.html', context)