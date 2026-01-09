from gettext import translation
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from account import models
from account.models import Category, Landlord, UserProfile
from .models import CgBill
from .forms import CgBillForm
from django.db.models import Q, Sum
from django.core.paginator import Paginator


#==========================
# List all Landlords (Seed Growers)
#==========================


from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render
from account.models import Landlord




@login_required
def seed_growers_list(request):
    profile = request.user.profile
    print(profile.com_id)  # Is it None?

    # Get the current user's profile and company ID
    user_profile = getattr(request.user, "profile", None)
    com_id = getattr(user_profile, "com_id", None)

    # Start with an empty queryset if com_id not found
    if not com_id:
        seed_growers_qs = Landlord.objects.none()
    else:
        # Base queryset: only category_id=3 for this company
        seed_growers_qs = Landlord.objects.filter(
            com_id=com_id,
            category_id=3
        ).order_by('LName')

    # Search/filtering
    search_query = request.GET.get('q', '').strip()
    if search_query:
        seed_growers_qs = seed_growers_qs.filter(
            LName__icontains=search_query
        )

    # Pagination
    page_number = request.GET.get('page', 1)
    paginator = Paginator(seed_growers_qs, 25)  # 25 growers per page
    page_obj = paginator.get_page(page_number)

    context = {
        'seed_growers': page_obj,
        'search': search_query,
    }

    return render(
        request,
        'seed_growers/about/seed_growers_list.html',
        context
    )


#==========================
# List all CgBill records
#==========================
from decimal import Decimal, InvalidOperation
from django.shortcuts import render
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.core.paginator import Paginator

from .models import CgBill
from account.models import UserProfile



@login_required
def cg_bill_list(request):
    # Get user profile
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    com_id = profile.com_id

    search_query = request.GET.get('search', '').strip()

    if com_id:
        bills_qs = CgBill.objects.filter(com_id=com_id)

        if search_query:
            # Try to convert search_query to decimal for numeric fields
            try:
                search_decimal = Decimal(search_query)
            except (InvalidOperation, ValueError):
                search_decimal = None

            bills_qs = bills_qs.filter(
                Q(bill_no__icontains=search_query) |
                Q(cc_ID__LName__icontains=search_query) |
                Q(Descr__icontains=search_query) |
                Q(entryperson__icontains=search_query) |
                (Q(credit_bill=search_decimal) if search_decimal is not None else Q()) |
                (Q(debt_bill=search_decimal) if search_decimal is not None else Q())
            )
    else:
        messages.warning(request, "Your company ID is not set.")
        bills_qs = CgBill.objects.none()

    # Order by recent entries
    bills_qs = bills_qs.order_by('-rtime')

    # Pagination
    paginator = Paginator(bills_qs, 10)  # 10 bills per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Totals for filtered queryset
    totals = bills_qs.aggregate(
        total_credit=Sum('credit_bill'),
        total_debt=Sum('debt_bill')
    )
    total_credit = totals.get('total_credit') or 0
    total_debt = totals.get('total_debt') or 0
    total_due = total_debt - total_credit

    # Totals per Customer Group (cc_ID)
    class TotalObj:
        def __init__(self, credit, debt):
            self.credit = credit
            self.debt = debt

    cg_totals = {}
    cg_ids = bills_qs.values_list('cc_ID', flat=True).distinct()

    for cg in cg_ids:
        agg = bills_qs.filter(cc_ID=cg).aggregate(
            total_credit=Sum('credit_bill'),
            total_debt=Sum('debt_bill')
        )
        credit = agg.get('total_credit') or 0
        debt = agg.get('total_debt') or 0
        cg_totals[cg] = TotalObj(credit, debt)

    return render(request, 'seed_growers/payment/cgbill_list.html', {
        'bills': page_obj,
        'search': search_query,
        'totals': totals,
        'total_due': total_due,
        'cg_totals': cg_totals
    })

    
    
#==========================
# Create new CgBill
#==========================
from django.conf import settings
import os

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import translation
from seed_growers.models import CgBill
from account.models import UserProfile
from seed_growers.forms import CgBillForm

@login_required
def cg_bill_create(request):
    # Get or create user profile
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = CgBillForm(request.POST, request.FILES, com_id=profile.com_id)

        # Debugging (optional)
        print("POST data:", request.POST)
        print("FILES:", request.FILES)

        if form.is_valid():
            bill = form.save(commit=False)
            
            # Auto assign fields
            bill.com_id = profile.com_id
            bill.byear = profile.byear
            bill.entryperson = profile.login_emp

            # Handle image safely
            if bill.image:
                try:
                    print("File path:", bill.image.path)
                except NotImplementedError:
                    print("File name:", bill.image.name)

            # Auto-generate bill_no if missing
            if not bill.bill_no:
                with transaction.atomic():
                    bill.bill_no = bill.generate_bill_no()  # ensure atomic

            bill.save()
            messages.success(request, "CgBill created successfully!")
            return redirect('seed_growers:cg_bill_list')
        else:
            print("Form errors:", form.errors)

    else:
        form = CgBillForm(com_id=profile.com_id)

    return render(request, 'seed_growers/payment/cgbill_form.html', {
        'form': form,
        'title': 'Add New CgBill'
    })

    
#==========================
# Edit existing CgBill
#==========================
@login_required
def cg_bill_edit(request, bill_no):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    cgbill = get_object_or_404(CgBill, bill_no=bill_no)

    if request.method == "POST":
        form = CgBillForm(request.POST, request.FILES, instance=cgbill, com_id=profile.com_id)
        if form.is_valid():
            bill = form.save(commit=False)
            
            # Ensure required fields remain intact
            bill.com_id = profile.com_id
            bill.byear = profile.byear
            bill.entryperson = profile.login_emp

            bill.save()
            messages.success(request, f"CgBill #{bill_no} updated successfully!")
            return redirect('seed_growers:cg_bill_list')
    else:
        form = CgBillForm(instance=cgbill, com_id=profile.com_id)

    return render(request, 'seed_growers/payment/cgbill_form.html', {
        'form': form,
        'title': f'Edit Bill {bill_no}',
        'cgbill': cgbill,
    })


#==========================
# Delete CgBill
#==========================
@login_required
def cg_bill_delete(request, bill_no):
    bill = get_object_or_404(CgBill, bill_no=bill_no)
    if request.method == "POST":
        bill.delete()
        messages.success(request, "CgBill deleted successfully!")
        return redirect('seed_growers:cg_bill_list')
    return render(request, 'seed_growers/payment/cgbill_confirm_delete.html', {'bill': bill})

#==========================
# View details of CgBill
#==========================
@login_required
def cg_bill_detail(request, pk):
    bill = get_object_or_404(CgBill, pk=pk)
    return render(request, 'seed_growers/cgbill_detail.html', {'bill': bill})
#=======================
# Bii date Search
#=======================
from django.db.models import Q
def bill_date_search(request):
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    search = request.GET.get('search', '')
    search = search.strip()  # ✅ Remove leading/trailing spaces
    
    cgbills = CgBill.objects.all().order_by('bill_no')
    
    # Date range search           
    if from_date and to_date:
        cgbills = cgbills.filter(sfdate__range=[from_date,to_date])
    
    # Only from date    
    elif from_date:
       cgbills = cgbills.filter(sfdate__gte=from_date)
        
    elif to_date:
        cgbills = cgbills.filter(sfdate__lte=to_date)   
        
    # Text search (Bill No / CG ID)
    
    if search:
        cgbills = cgbills.filter(
        Q(bill_no__icontains=search) |
        Q(cc_ID__LLordID__icontains=search) |
        Q(cc_ID__LName__icontains=search)
    )   
    totals = cgbills.aggregate(
    total_credit=Sum('credit_bill'),
    total_debt=Sum('debt_bill')
   )

    total_credit = totals['total_credit'] or 0
    total_debt = totals['total_debt'] or 0

    dues = total_debt - total_credit
        
    return render(request, 'seed_growers/payment/bill_date_search.html',
                  {'from_date' : from_date,
                   'to_date' : to_date,
                   'search' :  search,
                   'cgbills' : cgbills,     
                    'totals' : totals,
                    'dues' : dues,
                      })


#====================
# seed_growers/views.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from account.models import Landlord, Category

@login_required
def grower_list(request):
    """
    List growers with search, pagination, and AJAX inline edit support.
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    search_query = request.GET.get('search', '').strip()
    growers_qs = Landlord.objects.filter(com_id=profile.com_id, category_id=3).order_by('LName', 'FName')

    if search_query:
        growers_qs = growers_qs.filter(
            Q(LLordID__icontains=search_query) |
            Q(LName__icontains=search_query) |
            Q(FName__icontains=search_query) |
            Q(Address__icontains=search_query) |
            Q(LMobile__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    growers_qs = growers_qs.order_by('LName', 'FName')

    paginator = Paginator(growers_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    context = {
        "growers": page_obj,
        "categories": categories,
        "search_query": search_query
    }

    return render(request, "seed_growers/about/grower_list.html", context)


@login_required
def grower_edit_ajax(request):
    """
    AJAX view to update a grower inline.
    """
    if request.method == "POST":
        ll_id = request.POST.get("LLordID")
        try:
            grower = Landlord.objects.get(LLordID=ll_id)
        except Landlord.DoesNotExist:
            return JsonResponse({"success": False, "error": "Grower not found."})

        grower.LName = request.POST.get("LName", grower.LName)
        grower.FName = request.POST.get("FName", grower.FName)
        grower.Address = request.POST.get("Address", grower.Address)
        grower.LMobile = request.POST.get("LMobile", grower.LMobile)

        cat_id = request.POST.get("category")
        if cat_id:
            try:
                category = Category.objects.get(id=cat_id)
                grower.category = category
            except Category.DoesNotExist:
                grower.category = None
        else:
            grower.category = None

        grower.save()

        return JsonResponse({
            "success": True,
            "updated_grower": {
                "LLordID": grower.LLordID,
                "LName": grower.LName,
                "FName": grower.FName,
                "Address": grower.Address,
                "LMobile": grower.LMobile,
                "category_id": grower.category.id if grower.category else None,
                "category_name": grower.category.name if grower.category else ""
            }
        })

    return JsonResponse({"success": False, "error": "Invalid request"})


#========= CG Bank View Start======================
from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from .models import CGBank
from .forms import CGBankForm
from django.db.models import Q


def cg_bank_list(request):
    search = request.GET.get('q', '').strip()  # Remove extra spaces
    banks = CGBank.objects.all().order_by('LLid')

    if search:
        banks = banks.filter(
            
            Q(BankName__icontains=search) |
            Q(AcNo__icontains=search) |
            Q(AcTitle__icontains=search)
        )

    paginator = Paginator(banks, 10)  # 10 items per page
    page_number = request.GET.get('page')
    banks_page = paginator.get_page(page_number)

    context = {
        'banks': banks_page,
        'search': search,
    }
    return render(request, 'seed_growers/cgbank/cg_bank_list.html', context)


def cg_bank_add(request):
    if request.method == 'POST':
        form = CGBankForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('seed_growers:cg_bank_list')
    else:
        form = CGBankForm()

    return render(request, 'seed_growers/cgbank/cg_bank_form.html', {'form': form})

def cg_bank_edit(request, pk):
    bank = get_object_or_404(CGBank, pk=pk)
    if request.method == 'POST':
        form = CGBankForm(request.POST, instance=bank)
        if form.is_valid():
            form.save()
            return redirect('seed_growers:cg_bank_list')
    else:
        form = CGBankForm(instance=bank)

    return render(request, 'seed_growers/cgbank/cg_bank_form.html', {'form': form})

def cg_bank_delete(request, pk):
    bank = get_object_or_404(CGBank, pk=pk)
    if request.method == 'POST':
        bank.delete()
        return redirect('seed_growers:cg_bank_list')
    return render(request, 'seed_growers/cgbank/cg_bank_confirm_delete.html', {'bank': bank})

#======= CG Bank View End ================


# -------------------------------
# DANGEROUS TOOLS PAGE
# -------------------------------
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.apps import apps
from django.conf import settings
from django.utils.crypto import constant_time_compare

# Your utility functions
from seed_growers.utils import backup_table, reset_auto_increment


# @user_passes_test(lambda u: u.is_superuser)
def dangerous_tools(request):

    app_models = apps.get_app_config('seed_growers').get_models()
    model_names = [model.__name__ for model in app_models]

    if request.method == 'POST':

        input_pin = request.POST.get("pin", "").strip()
        model_name = request.POST.get("model_name", "")

        # PIN CHECK
        if not constant_time_compare(input_pin, str(settings.DANGEROUS_TOOLS_PIN)):
            messages.error(request, "❌ Wrong PIN! Action blocked.")
            return redirect('seed_growers:dangerous_tools')

        # MODEL CHECK
        try:
            Model = apps.get_model('seed_growers', model_name)
        except LookupError:
            messages.error(request, "❌ Invalid model selected.")
            return redirect('seed_growers:dangerous_tools')

        # AUTO BACKUP
        backup_file = backup_table(Model)

        # DELETE ALL RECORDS
        deleted_count, _ = Model.objects.all().delete()

        # RESET AUTO INCREMENT / PRIMARY KEY
        reset_auto_increment(Model._meta.db_table, Model)

        messages.warning(
            request,
            f"⚠️ Deleted {deleted_count} rows from {model_name}. "
            f"Backup saved at: {backup_file}"
        )

        return redirect('seed_growers:dangerous_tools')

    return render(request, 'seed_growers/dangerous_tools.html', {
        'model_list': model_names,
    })


from django.shortcuts import render
from django.db.models import Q, Sum
from common.models import Invoice

def invoice_search(request):
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    search = request.GET.get('search')

    invoices = Invoice.objects.all().order_by('invoice_no')

    # Date range search
    if from_date and to_date:
        invoices = invoices.filter(sfdate__range=[from_date, to_date])
    elif from_date:
        invoices = invoices.filter(sfdate__gte=from_date)
    elif to_date:
        invoices = invoices.filter(sfdate__lte=to_date)

    # Text search (invoice number / customer name)
    if search:
        invoices = invoices.filter(
            Q(invoice_no__icontains=search) |
            Q(customer_name__icontains=search)
        )

    # Totals calculation
    totals = invoices.aggregate(
        total_amount=Sum('total_amount'),
        total_paid=Sum('paid_amount'),
        total_due=Sum('total_amount') - Sum('paid_amount')
    )

    context = {
        'from_date': from_date,
        'to_date': to_date,
        'search': search,
        'invoices': invoices,
        'totals': totals,
    }

    return render(request, 'seed_growers/invoice/invoice_search.html', context)
