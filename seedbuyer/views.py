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
            category_id=4   # ✅ Seed Buyer Company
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
    category_id = request.POST.get('category_id')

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
    if category_id:
        try:
            grower.category = Category.objects.get(id=category_id)
        except (Category.DoesNotExist, ValueError):
            return JsonResponse({'success': False, 'error': 'Invalid category.'}, status=400)
    else:
        grower.category = None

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
            'category_id': grower.category.id if grower.category else '',
            'category_name': grower.category.name if grower.category else '-'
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
from django.db.models import Q, Sum
@login_required
def bill_date_search(request):
    com_id = get_user_com_id(request.user)
    byear = request.user.profile.byear

    bills = SBCBill.objects.filter(com_id=com_id, byear=byear).order_by('-bill_no')

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    search = request.GET.get('search', '')
    search = search.strip()  # ✅ Remove leading/trailing spaces

    if start_date and end_date:
        bills = bills.filter(bill_date__range=[start_date, end_date])
    # Only from date    
    elif start_date:
       bills = bills.filter(bill_date__gte=start_date)
    # Only end date      
    elif end_date:
        bills = bills.filter(bill_date__lte=end_date)  
    
    if search:
        bills = bills.filter(
        Q(bill_no__icontains=search) |
        Q(cc_ID__LName__icontains=search) |
        Q(cc_ID__LLordID__icontains=search)
    )
    totals = bills.aggregate(
        total_credit=Sum('credit_bill'),
        total_debt=Sum('debt_bill')      
        
    )
    total_credit = totals['total_credit'] or 0
    total_debt = totals['total_debt'] or 0
    dues = total_debt - total_credit
    
    
    context = {
        'bills': bills,
        'start_date': start_date,
        'end_date': end_date,
        'search': search,
        'dues' : dues,
        'totals': totals,
        
    }
    return render(request, "seedbuyer/bill/bill_date_search.html", context)


# =========================
# Bill List
# =========================
@login_required
def sbc_bill_list(request):
    com_id = get_user_com_id(request.user)
    byear = request.user.profile.byear
    bills = SBCBill.objects.filter(com_id=com_id, byear=byear).order_by('-bill_date')
    return render(request, 'seedbuyer/bill/bill_list.html', {'bills': bills})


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
        form = SBCBillForm(request.POST, request.FILES)
        if form.is_valid():
            bill = form.save(commit=False)

            # auto fields
            bill.entryperson = profile.login_emp
            bill.byear = profile.byear
            bill.com_id = profile.com_id
            bill.rtime = timezone.now()
            

            bill.save()
            messages.success(request, "SBC Bill সফলভাবে সংরক্ষণ করা হয়েছে।")
            return redirect('seedbuyer:sbc_bill_list')
        else:
            print(form.errors)  # 👈 debug
            messages.error(request, "ফর্মে ভুল আছে।")
    else:
        form = SBCBillForm()

    return render(request, 'seedbuyer/bill/bill_form.html', {'form': form})




# Edit SBCBill
@login_required
def sbc_bill_edit(request, bill_no):
    profile = get_user_com_profile(request.user)
    bill = get_object_or_404(SBCBill, bill_no=bill_no)

    if request.method == 'POST':
        form = SBCBillForm(request.POST, request.FILES, instance=bill)
        if form.is_valid():
            bill = form.save(commit=False)
            bill.com_id = profile.com_id
            bill.byear = profile.byear
            bill.entryperson = profile.login_emp
            bill.save()
            return redirect('seedbuyer:sbc_bill_list')
    else:
        form = SBCBillForm(instance=bill)

    return render(request, 'seedbuyer/bill/bill_form.html', {'form': form})

from django.db.models import (
    Sum, F, FloatField, ExpressionWrapper,
    Count, Case, When, Value
)
from decimal import Decimal

def sbc_total_bill(request):
    com_id = get_user_com_id(request.user)
    byear = request.user.profile.byear
    bills = SBCBill.objects.filter(
        cc_ID__category=4,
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
        cc_ID__category=4,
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
        last_bill.due = (last_bill.debt_bill or Decimal('0.0')) - (last_bill.credit_bill or Decimal('0.0'))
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

    # Seed Production Info
    landlords = Landlord.objects.filter(com_id=user_com_id, category_id=3 )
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