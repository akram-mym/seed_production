from gettext import translation
from re import search
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from account import models
from account.models import BlockName, Category, HVariety, Landlord, UserProfile
from .models import CgBill, SeedProductionInfo, SeedSendToSPPC
from .forms import CgBillForm, SeedProductionInfoForm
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
    user_com_id = profile.com_id
    user_byear = profile.byear


    search_query = request.GET.get('search', '').strip()

    if user_com_id:
        bills_qs = CgBill.objects.filter(com_id=user_com_id, byear=user_byear).order_by('bill_no')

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
                Q(entryperson__em_Name__icontains=search_query) |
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

# Total Cg bill PDFList all SeedSendToSPPC recordsT
#==========================
from django.http import HttpResponse
from django.db.models import Sum, F, FloatField, ExpressionWrapper
from django.contrib.staticfiles import finders
from datetime import datetime

from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, Image
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4

from .models import CgBill


def total_cg_export_pdf(request):

    user = request.user.profile
    user_com_id = user.com_id
    user_byear = user.byear
    user_company_name =user.com_id.cname if user.com_id.cname else None

    print("Company Name:", user_company_name)   # Debugging line
    # ======================
    # 📊 DATA (same as your view)
    # ======================
    cgbills = CgBill.objects.filter(
        cc_ID__category=3,
        com_id=user_com_id,
        byear=user_byear
    )

    landlord_totals = (
        cgbills.values('cc_ID', 'cc_ID__LName')
        .annotate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),
            total_due=Sum(F('debt_bill') - F('credit_bill'), output_field=FloatField()),
            credit_bill_percentage=ExpressionWrapper(
                Sum('credit_bill') * 100.0 / Sum('debt_bill'),
                output_field=FloatField()
            ),
            bill_count=Sum(1),
        )
        .order_by('cc_ID__LName')
    )

    grand_totals = cgbills.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
        total_credit_percentage=ExpressionWrapper(
            Sum('credit_bill') * 100.0 / Sum('debt_bill'),
            output_field=FloatField()
        )
    )

    grand_total_due = (grand_totals['total_debt'] or 0) - (grand_totals['total_credit'] or 0)

    # ======================
    # 📄 RESPONSE
    # ======================
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename=cg_bill_summary.pdf'

    doc = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=20,
        leftMargin=20,
        topMargin=40,
        bottomMargin=60
    )

    styles = getSampleStyleSheet()
    elements = []

    # ======================
    # 🏢 LOGO (FIXED SAFE WAY)
    # ======================
    #logo_path = finders.find("images/company_logo.png") # Adjust path as needed

    # if logo_path:
    #     logo = Image(logo_path, width=60, height=60)
    #     elements.append(logo)

    # ======================
    # 🏢 HEADER
    # ======================
    elements.append(Paragraph("<b>{user_company_name}</b>", styles['Title']))
    elements.append(Paragraph("CG Bills Summary Report", styles['Heading3']))
    elements.append(Spacer(1, 10))

    # ======================
    # 📊 TABLE
    # ======================
    data = [[
        "Seed Growers",
        "Bills",
        "Debt",
        "Credit",
        "Due",
        "Credit %"
    ]]

    for l in landlord_totals:
        debt = l['total_debt'] or 0
        credit = l['total_credit'] or 0
        due = debt - credit

        percent = l['credit_bill_percentage'] or 0

        data.append([
            f"{l['cc_ID__LName']} ({l['cc_ID'][-7:] if l['cc_ID'] else ''})",
            l['bill_count'] or 0,
            round(debt, 2),
            round(credit, 2),
            round(due, 2),
            f"{round(percent, 2)}%"
        ])

    data.append([
        "GRAND TOTAL",
        "",
        round(grand_totals['total_debt'] or 0, 2),
        round(grand_totals['total_credit'] or 0, 2),
        round(grand_total_due, 2),
        f"{round(grand_totals['total_credit_percentage'] or 0, 2)}%"
    ])

    table = Table(data, repeatRows=1)

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),

        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),

        ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
    ]))

    elements.append(table)

    # ======================
    # ✍️ SIGNATURE BOX
    # ======================
    elements.append(Spacer(1, 40))
    elements.append(Paragraph("__________________________", styles['Normal']))
    elements.append(Paragraph("Manager Approval Signature", styles['Normal']))

    # ======================
    # 🖨️ FOOTER (PAGE + DATE + SYSTEM)
    # ======================
    def footer(canvas, doc):
        canvas.saveState()

        page = canvas.getPageNumber()
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        canvas.setFont('Helvetica', 9)
        canvas.drawString(30, 20, "Generated by system")
        canvas.drawString(250, 20, now)
        canvas.drawRightString(550, 20, f"Page {page}")

        canvas.restoreState()

    doc.build(elements, onFirstPage=footer, onLaterPages=footer)

    return response
    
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
        # print("POST data:", request.POST)
        # print("FILES:", request.FILES)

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
from datetime import datetime
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404


@login_required
def cg_bill_edit(request, bill_no):
    # Get user profile
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    # Get the bill to edit
    cgbill = get_object_or_404(CgBill, bill_no=bill_no)

    if request.method == "POST":
        # Bind form with POST data and files
        form = CgBillForm(request.POST, request.FILES, instance=cgbill, com_id=profile.com_id)

        if form.is_valid():
            # Save form but don't commit yet
            bill = form.save(commit=False)

            # --- Handle sfdate properly ---
            # sfdate_str = request.POST.get('sfdate')
            # if sfdate_str:
            #     bill.sfdate = datetime.strptime(sfdate_str, '%Y-%m-%d').date()

            # --- Ensure required fields ---
            bill.com_id = profile.com_id
            bill.byear = profile.byear              # must be a Byear instance
            bill.entryperson = profile.login_emp

            # --- Handle cc_ID (Landlord FK) ---
            # cc_id_value = request.POST.get('cc_ID')
            # if cc_id_value:
            #     # Assign by instance
            #     try:
            #         bill.cc_ID = Landlord.objects.get(pk=cc_id_value)
            #     except Landlord.DoesNotExist:
            #         messages.error(request, f"Selected Landlord ({cc_id_value}) does not exist.")
            #         return redirect('seed_growers:cg_bill_edit', bill_no=bill_no)

            # Save the bill
            bill.save()

            messages.success(request, f"CgBill #{bill_no} updated successfully!")
            return redirect('seed_growers:cg_bill_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        # GET request: populate form with instance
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

@login_required
def bill_date_search(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
    
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    search = request.GET.get('search', '')
    search = search.strip()  # ✅ Remove leading/trailing spaces
    
    cgbills = CgBill.objects.filter(com_id=user_com_id, byear=user_byear).order_by('bill_no')
    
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


from django.db.models import Sum, F, FloatField, ExpressionWrapper

@login_required
def cgbill_total_bill(request):
    user, created = UserProfile.objects.get_or_create(user=request.user)
    user_com_id = user.com_id
    user_byear = user.byear
    

    # Filter CgBill for category 3 Landlords and this company
    cgbills = CgBill.objects.filter(cc_ID__category=3, com_id=user_com_id, byear=user_byear).order_by('cc_ID__LName')
    
    # Compute total credit first (needed for percentage)
    total_credit = cgbills.values('cc_ID', 'cc_ID__LName').aggregate(total=Sum('credit_bill'))['total'] or 1  # avoid division by zero 
    
    # Group by Landlord
    landlord_totals = (
        cgbills
        .values('cc_ID', 'cc_ID__LName')  # group by Landlord
        .annotate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),
            total_due=Sum(F('debt_bill') - F('credit_bill'), output_field=FloatField()),
            credit_bill_percentage=ExpressionWrapper(
            Sum('credit_bill') * 100.0 / Sum('debt_bill'),
            output_field=FloatField()
        ),            
            bill_count=Sum(1),  # optional: number of bills
        )
        .order_by('cc_ID__LName')
    )

    # Overall totals
    grand_totals = cgbills.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
        total_credit_percentage=ExpressionWrapper(
        Sum('credit_bill') * 100.0 / Sum('debt_bill'),
        output_field=FloatField(), 
        )
    )
    grand_total_due = (grand_totals['total_debt'] or 0) - (grand_totals['total_credit'] or 0)

    return render(request, 'seed_growers/payment/cgbill_total_bill.html', {
        'landlord_totals': landlord_totals,
        'grand_totals': grand_totals,
        'grand_total_due': grand_total_due
    })

# ============================
# seed-growers-report-views-end
# ============================

# from decimal import Decimal

# from django.shortcuts import render
# from django.db.models import Sum, OuterRef, Subquery, DecimalField
# from django.db.models.functions import Coalesce

# from .models import CgBill
# from account.models import Landlord, ComProductDelivery, UserProfile


# def seed_grower_report(request):
#     user, created = UserProfile.objects.get_or_create(user=request.user)

#     selected_byear = user.byear

#     # -------------------------
#     # Subqueries
#     # -------------------------

#     debt_sq = (
#         CgBill.objects
#         .filter(cc_ID=OuterRef('pk'), byear_id=selected_byear)
#         .values('cc_ID')
#         .annotate(total=Sum('debt_bill'))
#         .values('total')
#     )

#     credit_sq = (
#         CgBill.objects
#         .filter(cc_ID=OuterRef('pk'), byear_id=selected_byear)
#         .values('cc_ID')
#         .annotate(total=Sum('credit_bill'))
#         .values('total')
#     )

#     delivery_sq = (
#         ComProductDelivery.objects
#         .filter(landlord=OuterRef('pk'), byear_id=selected_byear)
#         .values('landlord')
#         .annotate(total=Sum('amount'))
#         .values('total')
#     )

#     # -------------------------
#     # Main Queryset
#     # -------------------------

#     growers = (
#         Landlord.objects
#         .filter(category=3)
#         .annotate(
#             total_debt=Coalesce(
#                 Subquery(debt_sq),
#                 Decimal('0.00'),
#                 output_field=DecimalField(max_digits=18, decimal_places=2)
#             ),
#             total_credit=Coalesce(
#                 Subquery(credit_sq),
#                 Decimal('0.00'),
#                 output_field=DecimalField(max_digits=18, decimal_places=2)
#             ),
#             total_delivery_amount=Coalesce(
#                 Subquery(delivery_sq),
#                 Decimal('0.00'),
#                 output_field=DecimalField(max_digits=18, decimal_places=2)
#             ),
#         )
#         .order_by('LName', 'LLordID')
#     )

#     # -------------------------
#     # Report Calculation
#     # -------------------------

#     report_data = []

#     grand_debt = Decimal('0.00')
#     grand_credit = Decimal('0.00')
#     grand_due = Decimal('0.00')
#     grand_delivery = Decimal('0.00')

#     for g in growers:

#         due = g.total_debt - (g.total_credit + g.total_delivery_amount)

#         credit_percent = (
#             ((g.total_credit + g.total_delivery_amount) / g.total_debt) * 100
#             if g.total_debt > 0 else 0
#         )

#         report_data.append({
#             'grower': g,
#             'total_debt': g.total_debt,
#             'total_credit': g.total_credit,
#             'total_due': due,
#             'total_delivery_amount': g.total_delivery_amount,
#             'credit_percent': round(credit_percent, 2),
#         })

#         grand_debt += g.total_debt
#         grand_credit += g.total_credit
#         grand_due += due
#         grand_delivery += g.total_delivery_amount

#     grand_credit_percent = (
#         ((grand_credit + grand_delivery) / grand_debt) * 100
#         if grand_debt > 0 else 0
#     )

#     context = {
#         'report_data': report_data,
#         'grand_debt': grand_debt,
#         'grand_credit': grand_credit,
#         'grand_due': grand_due,
#         'grand_delivery': grand_delivery,
#         'grand_credit_percent': round(grand_credit_percent, 2),
#     }

#     return render(
#         request,
#         'seed_growers/reports/seed_grower_report.html',
#         context
#     )

#=======THIS VERY MUCH HARD TO UNDERSTAND BUT FASTER ========
from decimal import Decimal

from django.shortcuts import render
from django.db.models import Sum

from .models import CgBill
from account.models import Landlord, ComProductDelivery, UserProfile


def seed_grower_report(request):
    user, created = UserProfile.objects.get_or_create(user=request.user)
    selected_byear = user.byear

    # --------------------------------------
    # 1. Aggregate ALL bills in ONE query
    # --------------------------------------
    bill_data = (
        CgBill.objects
        .filter(byear_id=selected_byear)
        .values('cc_ID')
        .annotate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),
        )
    )

    bill_map = {
        row['cc_ID']: row for row in bill_data
    }

    # --------------------------------------
    # 2. Aggregate ALL deliveries in ONE query
    # --------------------------------------
    delivery_data = (
        ComProductDelivery.objects
        .filter(byear_id=selected_byear)
        .values('landlord')
        .annotate(
            total_delivery_amount=Sum('amount')
        )
    )

    delivery_map = {
        row['landlord']: row['total_delivery_amount']
        for row in delivery_data
    }

    # --------------------------------------
    # 3. Fetch growers (no joins/subqueries)
    # --------------------------------------
    growers = Landlord.objects.filter(category=3).order_by('LName', 'LLordID')

    # --------------------------------------
    # 4. Build report in Python
    # --------------------------------------
    report_data = []

    grand_debt = Decimal('0.00')
    grand_credit = Decimal('0.00')
    grand_due = Decimal('0.00')
    grand_delivery = Decimal('0.00')

    for g in growers:
        bill = bill_map.get(g.pk, {})
        delivery = delivery_map.get(g.pk, Decimal('0.00'))

        total_debt = bill.get('total_debt') or Decimal('0.00')
        total_credit = bill.get('total_credit') or Decimal('0.00')
        total_delivery = delivery or Decimal('0.00')

        due = total_debt - (total_credit + total_delivery)

        credit_percent = (
            ((total_credit + total_delivery) / total_debt) * 100
            if total_debt > 0 else 0
        )

        report_data.append({
            'grower': g,
            'total_debt': total_debt,
            'total_credit': total_credit,
            'total_due': due,
            'total_delivery_amount': total_delivery,
            'credit_percent': round(credit_percent, 2),
        })

        grand_debt += total_debt
        grand_credit += total_credit
        grand_due += due
        grand_delivery += total_delivery

    grand_credit_percent = (
        ((grand_credit + grand_delivery) / grand_debt) * 100
        if grand_debt > 0 else 0
    )

    context = {
        'report_data': report_data,
        'grand_debt': grand_debt,
        'grand_credit': grand_credit,
        'grand_due': grand_due,
        'grand_delivery': grand_delivery,
        'grand_credit_percent': round(grand_credit_percent, 2),
    }

    return render(
        request,
        'seed_growers/reports/seed_grower_report.html',
        context
    )
#======================================================================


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
            Q(LMobile__icontains=search_query)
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

@login_required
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

@login_required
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
@login_required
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
@login_required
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
@login_required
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

@login_required
def  seed_production_info_list(request):
    user_profile = UserProfile.objects.get(user=request.user)
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
    
    landlords = Landlord.objects.filter(com_id=user_com_id, category_id=3 )
    infos = SeedProductionInfo.objects.filter(person__in=landlords, byear=user_byear).order_by('person__LName')
    total_acre = infos.aggregate(total=Sum('land_acreage'))['total'] or 0
    total_quantity = infos.aggregate(total=Sum('quantity'))['total'] or 0
    total_price = infos.aggregate(total=Sum('total_price'))['total'] or 0
    
    
    return render(request, 'seed_growers/production/seed_production_info_list.html',
                  {'infos': infos,
                   'total_acre': total_acre,
                   'total_quantity': total_quantity,
                   'total_price': total_price,
                   })
@login_required
def seed_production_info_add(request):
    user_profile = UserProfile.objects.get(user=request.user)
    
    user_byear = user_profile.byear
    user_login_emp = user_profile.login_emp
    if request.method == 'POST':
        form = SeedProductionInfoForm(request.POST)
        if form.is_valid():
            info = form.save(commit=False)
            info.created_by = user_login_emp           
            info.byear = user_byear 
            info.save()
            return redirect('seed_growers:seed_production_info_list')
    else:
        form = SeedProductionInfoForm()
    return render(request, 'seed_growers/production/seed_production_info_form.html', {'form': form})

@login_required
def seed_production_info_edit(request, pk):
    info = get_object_or_404(SeedProductionInfo, pk=pk)
    user_profile = UserProfile.objects.get(user=request.user)
    user_com_id = user_profile.com_id
    if request.method == 'POST':
        form = SeedProductionInfoForm(request.POST, instance=info)
        if form.is_valid():
            form.save()
            return redirect('seed_growers:seed_production_info_list')
    else:
        form = SeedProductionInfoForm(instance=info)
    return render(request, 'seed_growers/production/seed_production_info_form.html', {'form': form})


@login_required
def seed_production_info_delete(request, pk):
    info = get_object_or_404(SeedProductionInfo, pk=pk)
    if request.method == 'POST':    
        info.delete()
        return redirect('seed_growers:seed_production_info_list')     
    return render(request, 'seed_growers/production/seed_production_info_confirm_delete.html', {'info': info})


def seed_send_to_sppc(request):
    """
    SPPC তে বীজ পাঠানোর View
    """

    user_profile = UserProfile.objects.get(user=request.user)

    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
    user_login_emp = user_profile.login_emp

    # ব্লকের তালিকা
    blocks = BlockName.objects.all().order_by('b_id')

    # জাতের তালিকা
    varieties = HVariety.objects.all().order_by('variety_name')

    cg_list = Landlord.objects.filter(
        com_id=user_com_id,
        category_id=3
    ).order_by('LName')

    if request.method == 'POST':
        cg_id = request.POST.get('cc_list')
        bid = request.POST.get('bid')
        vno = request.POST.get('vno')
        adate = request.POST.get('adate')
        hvn = request.POST.get('HVN')
        sw = request.POST.get('sw')
        sm = request.POST.get('sm')
        tno = request.POST.get('TNO')
        dm = request.POST.get('dm')
        rcom = request.POST.get('rcom')
        ds = request.POST.get('ds')
        note = request.POST.get('note')

        img_file = request.FILES.get('img_file')

        try:
            # ✅ FIX: Convert IDs to objects
            cg = Landlord.objects.get(LLordID=cg_id)
            block = BlockName.objects.get(b_id=bid)

            SeedSendToSPPC.objects.create(
                cg_id=cg,   # ✅ object not string
                block=block,
                voucher_no=vno,
                picture_file=img_file,
                send_date=adate,
                variety_name=hvn,
                seed_weight=sw,
                seed_moisture=sm,
                truck_no=tno,
                driver_mobile=dm,
                receiver_company=rcom,
                destination=ds,
                note=note,
                byear=user_byear,
                com_id=user_com_id
            )

            messages.success(request, "SPPC তে বীজ সফলভাবে পাঠানো হয়েছে।")
            return redirect('seed_growers:seed_send_to_sppc')

        except Landlord.DoesNotExist:
            messages.error(request, "Landlord খুঁজে পাওয়া যায়নি।")

        except BlockName.DoesNotExist:
            messages.error(request, "Block খুঁজে পাওয়া যায়নি।")

        except Exception as e:
            messages.error(request, f"Error: {e}")

    context = {
        'blocks': blocks,
        'varieties': varieties,
        'cg_list': cg_list,
    }

    return render(
        request,
        'seed_growers/seed_transport/seed_send_to_sppc.html',
        context
    )
    
    
from django.shortcuts import render, redirect, get_object_or_404
from .models import SeedSendToSPPC
from django.core.paginator import Paginator
from django.db.models import Q, Sum

def seed_send_to_sppc_list(request):
    
    search = request.GET.get('search')
    
    data = SeedSendToSPPC.objects.filter(
         com_id=request.user.profile.com_id,
         byear=request.user.profile.byear
         ).order_by('-id')

    if search:
        data = data.filter(
            Q(voucher_no__icontains=search) |
            Q(block__icontains=search) |
            Q(variety_name__icontains=search) |
            Q(truck_no__icontains=search) |
            Q(receiver_company__icontains=search) |
            Q(destination__icontains=search) |
            Q(cg_id__LName__icontains=search) |            
            Q(seed_weight__icontains=search)
        )
    # data = SeedSendToSPPC.objects.all(         
    #      ).order_by('-id')
    
    
    total_weight = data.aggregate(total=Sum('seed_weight'))['total'] or 0
    # total_weight = data.aggregate(total=models.Sum('seed_weight'))['total'] or 0
    
    

    paginator = Paginator(data, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'seed_growers/seed_transport/seed_send_to_sppc_list.html', {
        'data': page_obj,
        'search': search,
        'total_weight': total_weight,

    })    
# ==========================
# word, excel, pdf export views
# =========================


from django.shortcuts import get_object_or_404
from urllib.parse import unquote

from .models import SeedSendToSPPC

from django.http import HttpResponse
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from django.conf import settings
import os


def export_cg_word(request, cg):
    
    # Step 1: validate cg
    if not cg:
        return HttpResponse("CG not provided", status=400)

    # Step 2: queryset
    records = SeedSendToSPPC.objects.filter(
        com_id=request.user.profile.com_id,
        byear=request.user.profile.byear,
        cg_id=cg
    ).select_related('cg_id').order_by('-id')

    # Step 3: empty check
    if not records.exists():
        return HttpResponse("No records found.", status=404)

    first = records.first()

    cg_name = getattr(first.cg_id, "LName", "")
    b_year = getattr(first, "byear", "")

    # ---------------- DOC GENERATION ----------------
    doc = Document()

    section = doc.sections[0]
    header = section.header

    table = header.add_table(rows=1, cols=2, width=Inches(6.5))
    table.autofit = False

    # LOGO
    logo_cell = table.cell(0, 0)
    logo_path = os.path.join(settings.BASE_DIR, "static/images/logo.png")

    try:
        run = logo_cell.paragraphs[0].add_run()
        run.add_picture(logo_path, width=Inches(1.0))
    except:
        logo_cell.text = "LOGO"

    # TITLE
    title_cell = table.cell(0, 1)
    p1 = title_cell.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER

    r1 = p1.add_run("AGRI SEED COMPANY PVT. LTD.\n")
    r1.bold = True
    r1.font.size = Pt(16)

    r2 = p1.add_run("Quality Seeds for a Better Tomorrow")
    r2.font.size = Pt(11)

    doc.add_paragraph("")

    # REPORT TITLE
    h = doc.add_heading(f"CG Report: {cg}", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph("")

    # META TABLE
    meta = doc.add_table(rows=2, cols=2)
    meta.style = "Table Grid"

    meta.cell(0, 0).text = "CG Name"
    meta.cell(0, 1).text = str(cg_name)

    meta.cell(1, 0).text = "B Year"
    meta.cell(1, 1).text = str(b_year)

    doc.add_paragraph("")

    # ---------------- DATA TABLE (FIXED) ----------------
    table = doc.add_table(rows=1, cols=8)   # ✅ FIXED
    table.style = "Table Grid"

    hdr = table.rows[0].cells
    hdr[0].text = "Challan No"
    hdr[1].text = "Date"
    hdr[2].text = "Variety"
    hdr[3].text = "Weight"
    hdr[4].text = "Moisture"
    hdr[5].text = "Truck"
    hdr[6].text = "Receiver"
    hdr[7].text = "Destination"

    for item in records:
        row = table.add_row().cells
        row[0].text = str(item.voucher_no or "")
        row[1].text = str(item.send_date or "")
        row[2].text = str(item.variety_name or "")
        row[3].text = str(item.seed_weight or "")
        row[4].text = str(item.seed_moisture or "")
        row[5].text = str(item.truck_no or "")
        row[6].text = str(item.receiver_company or "")
        row[7].text = str(item.destination or "")
        
        
        

    # ---------------- SIGNATURE (NO BORDER TABLE) ----------------
    doc.add_paragraph("\n")

    sig = doc.add_table(rows=3, cols=2)
    sig.style = "Table Grid"

    # remove borders
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tbl = sig._element
    tblPr = tbl.tblPr

    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'nil')
        borders.append(e)

    tblPr.append(borders)

    # Row 1
    sig.cell(0, 0).text = f"CG: {cg_name}\n\nSignature: ____________"
    sig.cell(0, 1).text = "Authorized\n\nSignature: ____________"

    # Row 2
    cell = sig.cell(1, 0).merge(sig.cell(1, 1))
    cell.text = "Director, Sonali Agro Firm.\n\nSignature: ____________"

    # Row 3
    sig.cell(2, 0).text = "Date: ____________"
    sig.cell(2, 1).text = "Place: ____________"

    # RESPONSE
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

    response["Content-Disposition"] = f'attachment; filename="cg_report_{cg}.docx"'

    doc.save(response)
    return response


import openpyxl
from django.http import HttpResponse
from .models import SeedSendToSPPC


def export_seed_send_excel(request):

    mode = request.GET.get('mode', 'all')  # all | page | filtered

    base_qs = SeedSendToSPPC.objects.filter(
        com_id=request.user.profile.com_id,
        byear=request.user.profile.byear
    ).order_by('-id')

    # 🔎 FILTERED MODE
    search = request.GET.get('search', '')
    if search:
        base_qs = base_qs.filter(
            voucher_no__icontains=search
        )

    # 📄 PAGE MODE (export only current page)
    if mode == 'page':
        page = int(request.GET.get('page', 1))
        per_page = 10
        start = (page - 1) * per_page
        end = start + per_page
        data = base_qs[start:end]

    # 🔎 FILTERED MODE (search only)
    elif mode == 'filtered':
        data = base_qs

    # 🌍 ALL DATA
    else:
        data = base_qs

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Seed SPPC"

    # Header
    ws.append([
        "ID", "CG", "ChallanNo", "Block", "Date",
        "Variety", "Weight", "Moisture", "Truck",
        "Receiver", "Destination"
    ])

    # Rows
    for i in data:
        ws.append([
            i.id,
            i.cg_id.LName if i.cg_id else "",
            i.voucher_no,
            i.block if i.block else "",
            str(i.send_date),
            i.variety_name,
            i.seed_weight,
            i.seed_moisture,
            i.truck_no,
            i.receiver_company,
            i.destination
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=seed_send.xlsx'

    wb.save(response)
    return response

    
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.lib import colors
from django.http import HttpResponse


def export_seed_send_pdf(request):

    mode = request.GET.get('mode', 'all')
    search = request.GET.get('search', '')

    data = SeedSendToSPPC.objects.filter(
        com_id=request.user.profile.com_id,
        byear=request.user.profile.byear
    ).order_by('-id')

    if search:
        data = data.filter(voucher_no__icontains=search)

    if mode == 'page':
        page = int(request.GET.get('page', 1))
        per_page = 10
        data = data[(page-1)*per_page:page*per_page]

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename=seed_send.pdf'

    doc = SimpleDocTemplate(response)

    table_data = [[
        "ID", "CG", "challanNo", "Block", "Date", "Weight"
    ]]

    for i in data:
        table_data.append([
            i.id,
            i.cg_id.LName if i.cg_id else "",
            i.voucher_no,
            i.block if i.block else "",
            str(i.send_date),
            str(i.seed_weight)
        ])

    table = Table(table_data)

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
    ]))

    doc.build([table])
    return response

from django.shortcuts import render, redirect, get_object_or_404
# from .models import SeedSendToSPPC, Block, Variety   # adjust model names

def seed_send_to_sppc_edit(request, id):

    obj = get_object_or_404(SeedSendToSPPC, id=id)
    user_com_id=request.user.profile.com_id,

    blocks = BlockName.objects.filter(com_id=user_com_id,)
    varieties = HVariety.objects.filter(company=user_com_id,)
    cg_list = Landlord.objects.filter(com_id=user_com_id, category_id=3).order_by('LName')

    if request.method == "POST":
    
        cc_list = request.POST.get('cc_list')
        if cc_list:
            obj.cg_id = Landlord.objects.filter(LLordID=cc_list).first()

        obj.block = request.POST.get('bid')
        obj.voucher_no = request.POST.get('vno')
        obj.send_date = request.POST.get('adate')
        obj.variety_name = request.POST.get('HVN')
        obj.seed_weight = request.POST.get('sw')
        obj.seed_moisture = request.POST.get('sm')
        obj.truck_no = request.POST.get('TNO')
        obj.driver_mobile = request.POST.get('dm')
        obj.receiver_company = request.POST.get('rcom')
        obj.destination = request.POST.get('ds')
        obj.note = request.POST.get('note')

        if request.FILES.get('img_file'):
            obj.picture_file = request.FILES.get('img_file')

        obj.save()

        return redirect('seed_growers:seed_send_to_sppc_list')

    context = {
        'seed': obj,
        'blocks': blocks,
        'varieties': varieties,
        'cg_list': cg_list,
    }

    return render(
        request,
        'seed_growers/seed_transport/seed_send_to_sppc_edit.html',
        context
    )

def seed_send_to_sppc_delete(request, id):
    
    obj = get_object_or_404(SeedSendToSPPC, id=id)
    obj.delete()

    return redirect('seed_growers:seed_send_to_sppc_list')