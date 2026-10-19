# ============================================================================
# IMPORTS
# ============================================================================

from dataclasses import field
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation
from urllib.parse import unquote

from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import (
    Q, Sum, Avg, F, FloatField, DecimalField,
    ExpressionWrapper, OuterRef, Subquery, Value, Count, Window
)
from django.db.models.functions import Coalesce
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import translation
from django.utils.crypto import constant_time_compare

# Third-party
import openpyxl
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.platypus import Image as ReportLabImage

# Local
from account.models import BlockName, Category, HVariety, Landlord, UserProfile
from account.models import ComProductDelivery
from common.models import Invoice

from .forms import CgBillForm, SeedProductionInfoForm, CGBankForm
from .models import CgBill, SeedProductionInfo, SeedSendToSPPC, CGBank
from .utils import apply_date_filter, backup_table, get_user_profile, reset_auto_increment

import json
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages

from account.models import Category, Landlord
from .models import CgBill
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import render

from seed_growers.utils import apply_date_filter_sppc


import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q, Sum
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse

from account.models import Category, Landlord
from .models import CgBill
import json
from datetime import datetime, timedelta
from decimal import Decimal
from django.db.models import Sum, Count, Avg
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import SeedSendToSPPC


# ============================================================================
# CONSTANTS
# ============================================================================

GROWER_CATEGORY = 4
ROWS_PER_PAGE_OPTIONS = [10, 20, 50, 100, 250, 500]
DEFAULT_PER_PAGE = 20


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================
ROWS_PER_PAGE_OPTIONS = [10, 20, 50, 100]


def paginate_queryset(queryset, request, default_per_page=20):
    """
    Reusable pagination helper.

    GET parameters:
        ?page=2
        ?per_page=20
    """

    try:
        per_page = int(
            request.GET.get(
                "per_page",
                default_per_page,
            )
        )
    except (TypeError, ValueError):
        per_page = default_per_page

    if per_page not in ROWS_PER_PAGE_OPTIONS:
        per_page = default_per_page

    paginator = Paginator(
        queryset,
        per_page,
    )

    page_obj = paginator.get_page(
        request.GET.get("page", 1)
    )

    return {
        "page_obj": page_obj,
        "paginator": paginator,
        "per_page": per_page,
        "rows_per_page": ROWS_PER_PAGE_OPTIONS,
    } 

def get_company_context(request):
    """Get company context from user profile."""
    try:
        profile = request.user.profile
        return {
            'profile': profile,
            'com_id': profile.com_id,
            'byear': profile.byear,
            'login_emp': profile.login_emp,
        }
    except AttributeError:
        return {
            'profile': None,
            'com_id': None,
            'byear': None,
            'login_emp': None,
        }


def get_grower_queryset(com_id, search_query=None):
    """Get base grower queryset with optional search."""
    if not com_id:
        return Landlord.objects.none()
    
    growers = Landlord.objects.filter(
        com_id=com_id,
        catagory_id=GROWER_CATEGORY
    ).select_related('b_id', 'catagory', 'com_id')
    
    if search_query:
        growers = growers.filter(
            Q(LLordID__icontains=search_query) |
            Q(FName__icontains=search_query) |
            Q(LName__icontains=search_query) |
            Q(Address__icontains=search_query) |
            Q(LMobile__icontains=search_query)
        )
    
    return growers


def safe_json_serialize(data):
    """JSON serialize with Decimal support."""
    def default_serializer(obj):
        if isinstance(obj, Decimal):
            return float(obj)
        if hasattr(obj, 'url'):
            return obj.url
        return str(obj)
    
    return json.dumps(data, default=default_serializer)


# ============================================================================
# GROWER LIST VIEW
# ============================================================================

import json
import logging
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db.models import Count, DecimalField, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import render

logger = logging.getLogger(__name__)


@login_required
def grower_list(request):
    """
    Display Contract Seed Growers with search, sorting and pagination.
    Optimized: aggregate in bulk instead of per-grower queries.
    """
    ctx = get_company_context(request)

    # ------------------------------------------------------------
    # Guard: company not set
    # ------------------------------------------------------------
    if not ctx.get("com_id"):
        messages.warning(request, "Please set your company profile first.")
        empty_paginator = Paginator([], 20)
        return render(request, "seed_growers/about/grower_list.html", {
            "growers": [],
            "page_obj": empty_paginator.get_page(1),
            "paginator": empty_paginator,
            "search_query": "",
            "sort": "FName",
            "per_page": 20,
            "rows_per_page": ROWS_PER_PAGE_OPTIONS,
            "categories": [],
            "growers_data_json": "[]",
            "total_count": 0,
            "start_index": 0,
            "end_index": 0,
        })

    com_id = ctx["com_id"]
    byear = ctx.get("byear")

    # ------------------------------------------------------------
    # Search + Sort
    # ------------------------------------------------------------
    search_query = request.GET.get("search", "").strip()
    growers = get_grower_queryset(com_id, search_query).select_related("catagory")

    sort = request.GET.get("sort", "FName").strip()
    sort_config = {
        "FName":    ("FName", "LName", "LLordID"),
        "-FName":   ("-FName", "LName", "LLordID"),
        "LName":    ("LName", "FName", "LLordID"),
        "-LName":   ("-LName", "FName", "LLordID"),
        "LLordID":  ("LLordID", "LName", "FName"),
        "-LLordID": ("-LLordID", "LName", "FName"),
        "LMobile":  ("LMobile", "LName", "FName", "LLordID"),
        "-LMobile": ("-LMobile", "LName", "FName", "LLordID"),
        "status":   ("status", "LName", "FName", "LLordID"),
        "-status":  ("-status", "LName", "FName", "LLordID"),
    }
    if sort not in sort_config:
        sort = "FName"
    growers = growers.order_by(*sort_config[sort])

    # ------------------------------------------------------------
    # Pagination
    # ------------------------------------------------------------
    try:
        per_page = int(request.GET.get("per_page", DEFAULT_PER_PAGE))
    except (TypeError, ValueError):
        per_page = DEFAULT_PER_PAGE
    if per_page not in ROWS_PER_PAGE_OPTIONS:
        per_page = DEFAULT_PER_PAGE

    paginator = Paginator(growers, per_page)
    try:
        page_obj = paginator.page(request.GET.get("page", 1))
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages or 1)

    current_growers = list(page_obj.object_list)
    grower_ids = [g.LLordID for g in current_growers]

    total_count = paginator.count
    start_index = page_obj.start_index()
    end_index = page_obj.end_index()

    # ------------------------------------------------------------
    # BULK aggregate bills & inputs for current page only
    # (avoids N+1 — one query each, not 5 per grower)
    # ------------------------------------------------------------
    bill_qs = CgBill.objects.filter(
        com_id=com_id,
        byear=byear,
        cc_ID__in=grower_ids,
    )

    bill_agg = {
        row["cc_ID"]: row
        for row in bill_qs.values("cc_ID").annotate(
            total_debt=Sum("debt_bill"),
            total_credit=Sum("credit_bill"),
            bill_count=Count("bill_no"),
        )
    }

    # Last credit bill per grower (one query per grower id but only 1 field)
    last_credit_map = {}
    for gid in grower_ids:
        val = (
            bill_qs.filter(cc_ID=gid)
            .order_by("-sfdate", "-rtime", "-bill_no")
            .values_list("credit_bill", flat=True)
            .first()
        )
        last_credit_map[gid] = float(val or 0)

    # Inputs (ComProductDelivery) in bulk
    input_agg = {
        row["landlord_id"]: float(row["total"] or 0)
        for row in ComProductDelivery.objects.filter(
            landlord_id__in=grower_ids,
            byear=byear,
        ).values("landlord_id").annotate(total=Sum("amount"))
    }

    # ------------------------------------------------------------
    # Build JSON payload for modal
    # ------------------------------------------------------------
    growers_data = []
    for g in current_growers:
        agg = bill_agg.get(g.LLordID, {})
        total_debt = float(agg.get("total_debt") or 0)
        total_credit = float(agg.get("total_credit") or 0)
        total_inputs = input_agg.get(g.LLordID, 0.0)
        bill_count = int(agg.get("bill_count") or 0)

        total_paid = total_credit + total_inputs
        total_due = total_debt - total_paid
        pct = (total_paid * 100.0 / total_debt) if total_debt else 0.0

        growers_data.append({
            "LLordID": str(g.LLordID),
            "FName": g.FName or "",
            "LName": g.LName or "",
            "Address": g.Address or "Not provided",
            "LMobile": g.LMobile or "Not provided",
            "status": g.status or "Active",
            "photo": g.photo.url if g.photo else None,
            "catagory_name": str(g.catagory) if g.catagory else "Seed Grower",
            "total_bills": bill_count,
            "last_credit_bill": last_credit_map.get(g.LLordID, 0.0),
            "total_bills_amount": round(total_debt, 2),
            "total_paid": round(total_paid, 2),
            "total_due": round(total_due, 2),
            "credit_bill_percentage": round(pct, 2),
        })

    try:
        growers_data_json = json.dumps(growers_data, default=str)
    except Exception:
        logger.exception("grower_list: JSON serialization failed")
        growers_data_json = "[]"

    # ------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------
    categories = Category.objects.filter(com_id=com_id).order_by("pk")

    # ------------------------------------------------------------
    # Context
    # ------------------------------------------------------------
    context = {
        "total_growers": total_count,
        "growers": current_growers,
        "page_obj": page_obj,
        "paginator": paginator,

        "total_count": total_count,
        "start_index": start_index,
        "end_index": end_index,
        "per_page": per_page,
        "rows_per_page": ROWS_PER_PAGE_OPTIONS,

        "search_query": search_query,
        "sort": sort,
        "selected_sort": sort,

        "categories": categories,
        "byear": byear,

        "growers_data_json": growers_data_json,
    }
    return render(request, "seed_growers/about/grower_list.html", context)

# ============================================================================
# GROWER EDIT VIEW
# ============================================================================

@login_required
def grower_edit(request, llord_id):
    """Edit grower information."""
    ctx = get_company_context(request)

    grower = get_object_or_404(
        Landlord,
        LLordID=llord_id,
        com_id=ctx['com_id'],
        catagory_id=GROWER_CATEGORY,
    )

    if request.method == 'POST':
        # ---- সাধারণ field আপডেট ----
        grower.FName = request.POST.get('FName', grower.FName).strip()
        grower.LName = request.POST.get('LName', grower.LName or '').strip()
        grower.Address = request.POST.get('Address', grower.Address or '').strip()
        grower.LMobile = request.POST.get('LMobile', grower.LMobile or '').strip()
        grower.status = request.POST.get('status', grower.status)

        # ---- Category update (safe + multi-tenant) ----
        cat_id = request.POST.get('catagory', '').strip()
        if cat_id:
            try:
                grower.catagory = Category.objects.get(
                    id=cat_id,
                    com_id=ctx['com_id'],   # ✅ একই company এর category হতে হবে
                )
            except (Category.DoesNotExist, ValueError, ValidationError):
                # ✅ silent pass নয় — user কে জানানো হচ্ছে
                messages.error(
                    request,
                    f"Invalid category selected (ID: {cat_id}). "
                    "Category was not changed."
                )
                # চাইলে এখানেই return redirect করে দিতে পারেন

        # ---- Photo update ----
        if 'photo' in request.FILES:
            grower.photo = request.FILES['photo']

        grower.save()
        messages.success(
            request,
            f"Grower {grower.LLordID} updated successfully!"
        )
        return redirect('seed_growers:grower_list')

    categories = (
        Category.objects
        .filter(com_id=ctx['com_id'])
        .order_by('pk')
    )

    return render(request, 'seed_growers/about/grower_edit.html', {
        'grower': grower,
        'categories': categories,
        'title': f'Edit Grower - {grower.LLordID}',
    })


# ============================================================================
# GROWER DELETE VIEW
# ============================================================================

@login_required
def grower_delete(request, llord_id):
    """Delete a grower."""
    ctx = get_company_context(request)
    
    grower = get_object_or_404(
        Landlord,
        LLordID=llord_id,
        com_id=ctx['com_id'],
        catagory_id=GROWER_CATEGORY
    )
    
    if request.method == 'POST':
        grower_id = grower.LLordID
        grower.delete()
        messages.success(request, f"Grower {grower_id} deleted successfully!")
        return redirect('seed_growers:grower_list')
    
    return render(request, 'seed_growers/about/grower_confirm_delete.html', {
        'grower': grower,
    })


# ============================================================================
# GROWER EDIT AJAX VIEW
# ============================================================================

@login_required
def grower_edit_ajax(request):
    """AJAX view to update a grower inline."""
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request"})
    
    llord_id = request.POST.get("LLordID")
    try:
        grower = Landlord.objects.get(LLordID=llord_id)
    except Landlord.DoesNotExist:
        return JsonResponse({"success": False, "error": "Grower not found."})
    
    grower.LName = request.POST.get("LName", grower.LName)
    grower.FName = request.POST.get("FName", grower.FName)
    grower.Address = request.POST.get("Address", grower.Address)
    grower.LMobile = request.POST.get("LMobile", grower.LMobile)
    
    cat_id = request.POST.get("category")
    if cat_id:
        try:
            grower.catagory = Category.objects.get(id=cat_id)
        except Category.DoesNotExist:
            grower.catagory = None
    else:
        grower.catagory = None
    
    grower.save()
    
    return JsonResponse({
        "success": True,
        "updated_grower": {
            "LLordID": grower.LLordID,
            "LName": grower.LName,
            "FName": grower.FName,
            "Address": grower.Address,
            "LMobile": grower.LMobile,
            "catagory_id": grower.catagory if grower.catagory else None,
            "category_name": grower.catagory if grower.catagory else ""
        }
    })


# ============================================================================
# GROWER EDIT VIEW
# ============================================================================

@login_required
def grower_edit(request, llord_id):
    """Edit grower information."""
    ctx = get_company_context(request)
    
    grower = get_object_or_404(
        Landlord,
        LLordID=llord_id,
        com_id=ctx['com_id'],
        catagory_id=GROWER_CATEGORY
    )
    
    if request.method == 'POST':
        grower.FName = request.POST.get('FName', grower.FName).strip()
        grower.LName = request.POST.get('LName', grower.LName or '').strip()
        grower.Address = request.POST.get('Address', grower.Address or '').strip()
        grower.LMobile = request.POST.get('LMobile', grower.LMobile or '').strip()
        grower.status = request.POST.get('status', grower.status)
        
        cat_id = request.POST.get('catagory')
        if cat_id:
            try:
                grower.catagory = Category.objects.get(id=cat_id)
            except Category.DoesNotExist:
                pass
        
        if 'photo' in request.FILES:
            grower.photo = request.FILES['photo']
        
        grower.save()
        messages.success(request, f"Grower {grower.LLordID} updated successfully!")
        return redirect('seed_growers:grower_list')
    
    categories = Category.objects.filter(com_id=ctx['com_id']).order_by('pk')
    
    return render(request, 'seed_growers/about/grower_edit.html', {
        'grower': grower,
        'categories': categories,
        'title': f'Edit Grower - {grower.LLordID}',
    })


# ============================================================================
# GROWER DELETE VIEW
# ============================================================================

@login_required
def grower_delete(request, llord_id):
    """Delete a grower."""
    ctx = get_company_context(request)
    
    grower = get_object_or_404(
        Landlord,
        LLordID=llord_id,
        com_id=ctx['com_id'],
        catagory_id=GROWER_CATEGORY
    )
    
    if request.method == 'POST':
        grower_id = grower.LLordID
        grower.delete()
        messages.success(request, f"Grower {grower_id} deleted successfully!")
        return redirect('seed_growers:grower_list')
    
    return render(request, 'seed_growers/about/grower_confirm_delete.html', {
        'grower': grower,
    })




# ============================================================================
# GROWER EDIT VIEW
# ============================================================================

@login_required
def grower_edit(request, llord_id):
    """
    Edit grower information.
    """
    ctx = get_company_context(request)
    
    # ✅ Get the grower using LLordID (primary key)
    grower = get_object_or_404(
        Landlord, 
        LLordID=llord_id,
        com_id=ctx['com_id'],
        catagory_id=GROWER_CATEGORY
    )
    
    if request.method == 'POST':
        # Update fields
        grower.FName = request.POST.get('FName', grower.FName).strip()
        grower.LName = request.POST.get('LName', grower.LName or '').strip()
        grower.Address = request.POST.get('Address', grower.Address or '').strip()
        grower.LMobile = request.POST.get('LMobile', grower.LMobile or '').strip()
        grower.status = request.POST.get('status', grower.status)
        
        # Update category if provided
        cat_id = request.POST.get('catagory')
        if cat_id:
            try:
                grower.catagory = Category.objects.get(id=cat_id)
            except Category.DoesNotExist:
                pass
        
        # Handle photo upload
        if 'photo' in request.FILES:
            grower.photo = request.FILES['photo']
        
        grower.save()
        messages.success(request, f"Grower {grower.LLordID} updated successfully!")
        return redirect('seed_growers:grower_list')
    
    # GET request - show edit form
    categories = Category.objects.filter(com_id=ctx['com_id']).order_by('pk')
    
    return render(request, 'seed_growers/about/grower_edit.html', {
        'grower': grower,
        'categories': categories,
        'title': f'Edit Grower - {grower.LLordID}',
    })


# ============================================================================
# GROWER DELETE VIEW
# ============================================================================

# @login_required
# def grower_delete(request, llord_id):
#     """
#     Delete a grower.
#     """
#     pass
    # ctx = get_company_context(request)
    
    # grower = get_object_or_404(
    #     Landlord, 
    #     LLordID=llord_id,
    #     com_id=ctx['com_id'],
    #     catagory_id=GROWER_CATEGORY
    # )
    
    # if request.method == 'POST':
    #     grower_id_display = grower.LLordID
    #     grower.delete()
    #     messages.success(request, f"Grower {grower_id_display} deleted successfully!")
    #     return redirect('seed_growers:grower_list')
    
    # return render(request, 'seed_growers/about/grower_confirm_delete.html', {
    #     'grower': grower,
    # })




# ============================================================================
# CG BILL CRUD VIEWS
# ============================================================================

@login_required
def cg_bill_list(request):
    """List all CG bills with search, sorting, and totals."""
    # ✅ get_company_context ব্যবহার করুন
    ctx = get_company_context(request)
    user_com_id = ctx['com_id']
    user_byear = ctx['byear']
    
    if not user_com_id:
        messages.warning(request, "Your company ID is not set.")
        bills_qs = CgBill.objects.none()
    else:
        bills_qs = CgBill.objects.select_related('cc_ID', 'entryperson', 'com_id', 'byear').filter(
            com_id=user_com_id, byear=user_byear
        )
    
    # Search
    search_query = request.GET.get('search', '').strip()
    if search_query:
        search_decimal = None
        try:
            search_decimal = Decimal(search_query)
        except (InvalidOperation, ValueError):
            pass
        
        search_filter = (
            Q(bill_no__icontains=search_query) |
            Q(cc_ID__LName__icontains=search_query) |
            Q(cc_ID__FName__icontains=search_query) |
            Q(cc_ID__LLordID__icontains=search_query) |
            Q(Descr__icontains=search_query) |
            Q(entryperson__em_Name__icontains=search_query)
        )
        
        if search_decimal is not None:
            search_filter |= Q(credit_bill=search_decimal) | Q(debt_bill=search_decimal)
        
        bills_qs = bills_qs.filter(search_filter)
    
    # Sorting
    sort = request.GET.get('sort', '-rtime').strip()
    allowed_sort = [
        'bill_no', '-bill_no', 'sfdate', '-sfdate',
        'cc_ID__FName', '-cc_ID__FName', 'cc_ID__LName', '-cc_ID__LName',
        'cc_ID__LLordID', '-cc_ID__LLordID',
        'debt_bill', '-debt_bill', 'credit_bill', '-credit_bill',
        'rtime', '-rtime'
    ]
    sort = sort if sort in allowed_sort else '-rtime'
    bills_qs = bills_qs.order_by(sort, '-bill_no')
    
    # Totals (before pagination)
    totals = bills_qs.aggregate(
        total_credit=Sum('credit_bill'),
        total_debt=Sum('debt_bill'),
    )
    total_credit = totals.get('total_credit') or Decimal('0')
    total_debt = totals.get('total_debt') or Decimal('0')
    total_due = total_debt - total_credit
    
    # Per-grower totals
    class TotalObj:
        def __init__(self, credit, debt):
            self.credit = credit
            self.debt = debt
    
    cg_totals = {}
    for cg in bills_qs.values_list('cc_ID', flat=True).distinct():
        agg = bills_qs.filter(cc_ID=cg).aggregate(
            total_credit=Sum('credit_bill'),
            total_debt=Sum('debt_bill'),
        )
        cg_totals[cg] = TotalObj(
            credit=agg.get('total_credit') or Decimal('0'),
            debt=agg.get('total_debt') or Decimal('0')
        )
    
    pagination = paginate_queryset(bills_qs, request)
    
    return render(request, 'seed_growers/payment/cgbill_list.html', {
        'bills': pagination['page_obj'],
        'page_obj': pagination['page_obj'],
        'search': search_query,
        'search_query': search_query,
        'sort': sort,
        'selected_sort': sort,
        'per_page': pagination['per_page'],
        'rows_per_page': pagination['rows_per_page'],
        'totals': totals,
        'total_credit': total_credit,
        'total_debt': total_debt,
        'total_due': total_due,
        'cg_totals': cg_totals,
    })

import requests
from django.conf import settings
from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect


def cg_bill_sms_send(request, bill_no):
    """Send SMS for a specific CG bill (only if sms_status is 'No')."""
    profile = get_user_profile(request)
    cgbill = get_object_or_404(
        CgBill,
        bill_no=bill_no,
        com_id=profile.com_id,
        byear=profile.byear,
    )

    # ১. শুধুমাত্র sms_status == "No" হলে SMS পাঠাবে
    if cgbill.sms_status != "No":
        messages.warning(
            request,
            f"SMS already sent for bill #{cgbill.bill_no}. No SMS was sent again.",
        )
        return redirect("seed_growers:cg_bill_list")

    # ২. মোবাইল নম্বর যাচাই
    mobile = cgbill.cc_ID.LMobile
    if not mobile:
        messages.error(
            request,
            f"Mobile number not found for bill #{cgbill.bill_no}.",
        )
        return redirect("seed_growers:cg_bill_list")

    # ২ক. এই cc_ID (grower)-এর সব bill-এর credit_bill যোগফল
    total_credit = (
        CgBill.objects
        .filter(
            cc_ID=cgbill.cc_ID,
            com_id=profile.com_id,
            byear=profile.byear,
        )
        .aggregate(total=Sum("credit_bill"))
        .get("total")
    ) or 0

    # ৩. SMS content তৈরি
    sms_content = (
        f"Dear {cgbill.cc_ID.FName}, your bill #{cgbill.bill_no} "
        f"dated {cgbill.sfdate} has  paid amount of {cgbill.credit_bill} "
        f"(total paid: {total_credit}) "
        f"and details : {cgbill.Descr} "
        f"and Byear : {cgbill.byear}. Please check your account."
    )

    # ৪. BulkSMSBD API payload
    payload = {
        "api_key": settings.BULKSMS_API_KEY,
        "senderid": settings.BULKSMS_SENDER_ID,   # ✅ "8809617611063"
        "number": mobile,
        "message": sms_content,
        "type": "text",
    }

    # ৫. API call এবং response handling
    try:
        response = requests.post(
            settings.BULKSMS_API_URL,
            data=payload,
            timeout=15,
        )
        response.raise_for_status()
        result = response.json()

        # BulkSMSBD সফল হলে response_code = 202
        if str(result.get("response_code")) == "202":
            cgbill.sms_status = "Yes"
            cgbill.save(update_fields=["sms_status"])
            messages.success(
                request,
                f"SMS sent successfully to {cgbill.cc_ID.FName}(mobile: {cgbill.cc_ID.LMobile}, credit: {cgbill.credit_bill}, total credit: {total_credit}).",
            )
        else:
            # API ব্যর্থ — sms_status পরিবর্তন হবে না, পরে retry করা যাবে
            messages.error(
                request,
                f"SMS failed. API response: "
                f"{result.get('response_code')} - "
                f"{result.get('success_message', 'Unknown error')}",
            )

    except requests.exceptions.RequestException as e:
        # Network / HTTP error — sms_status অপরিবর্তিত থাকবে
        messages.error(request, f"SMS sending failed: {e}")

    return redirect("seed_growers:cg_bill_list")



@login_required
def cg_bill_create(request):
    """Create a new CG bill."""
    profile = get_user_profile(request)
    
    if request.method == "POST":
        form = CgBillForm(request.POST, request.FILES, com_id=profile.com_id)
        if form.is_valid():
            bill = form.save(commit=False)
            bill.com_id = profile.com_id
            bill.byear = profile.byear
            bill.entryperson = profile.login_emp
            
            if not bill.bill_no:
                with transaction.atomic():
                    bill.bill_no = bill.generate_bill_no()
            
            bill.save()
            messages.success(request, "CgBill created successfully!")
            return redirect('seed_growers:cg_bill_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = CgBillForm(com_id=profile.com_id)
    
    return render(request, 'seed_growers/payment/cgbill_form.html', {
        'form': form,
        'title': 'Add New CgBill'
    })


@login_required
def cg_bill_edit(request, bill_no):
    """Edit an existing CG bill."""
    profile = get_user_profile(request)
    cgbill = get_object_or_404(CgBill, bill_no=bill_no)
    
    if request.method == "POST":
        form = CgBillForm(request.POST, request.FILES, instance=cgbill, com_id=profile.com_id)
        if form.is_valid():
            bill = form.save(commit=False)
            
            # Handle date separately
            sfdate_str = request.POST.get('sfdate')
            if sfdate_str:
                try:
                    bill.sfdate = datetime.strptime(sfdate_str, "%Y-%m-%d").date()
                except ValueError:
                    messages.error(request, "Invalid date format.")
                    return redirect('seed_growers:cg_bill_edit', bill_no=bill_no)
            
            bill.com_id = profile.com_id
            bill.byear = profile.byear
            bill.entryperson = profile.login_emp
            bill.save()
            
            messages.success(request, f"CgBill #{bill_no} updated successfully!")
            return redirect('seed_growers:cg_bill_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = CgBillForm(instance=cgbill, com_id=profile.com_id)
    
    return render(request, 'seed_growers/payment/cgbill_form.html', {
        'form': form,
        'title': f'Edit Bill {bill_no}',
        'cgbill': cgbill,
    })


@login_required
def cg_bill_delete(request, bill_no):
    """Delete a CG bill."""
    bill = get_object_or_404(CgBill, bill_no=bill_no)
    if request.method == "POST":
        bill.delete()
        messages.success(request, "CgBill deleted successfully!")
        return redirect('seed_growers:cg_bill_list')
    return render(request, 'seed_growers/payment/cgbill_confirm_delete.html', {'bill': bill})


@login_required
def cg_bill_detail(request, pk):
    """View CG bill details."""
    bill = get_object_or_404(CgBill, pk=pk)
    return render(request, 'seed_growers/cgbill_detail.html', {'bill': bill})


# ============================================================================
# CG BILL SEARCH & REPORT VIEWS
# ============================================================================

@login_required
def bill_date_search(request):
    """Search bills by date range with cumulative totals."""
    ctx = get_company_context(request)
    
    cgbills = CgBill.objects.filter(com_id=ctx['com_id'], byear=ctx['byear']).order_by('bill_no')
    
    # Date filters
    from_date = request.GET.get('from_date', '').strip()
    to_date = request.GET.get('to_date', '').strip()
    cgbills = apply_date_filter(cgbills, from_date, to_date)
    
    # Text search
    search = request.GET.get('search', '').strip()
    if search:
        cgbills = cgbills.filter(
            Q(bill_no__icontains=search) |
            Q(cc_ID__LLordID__icontains=search) |
            Q(cc_ID__LName__icontains=search)
        )
    
    # Totals (before pagination)
    totals = cgbills.aggregate(
        total_credit=Sum('credit_bill'),
        total_debt=Sum('debt_bill'),
    )
    total_credit = totals.get('total_credit') or 0
    total_debt = totals.get('total_debt') or 0
    dues = total_debt - total_credit
    
    # Cumulative credit (before pagination)
    cgbills = cgbills.annotate(
        cumulative_credit=Window(
            expression=Sum(Coalesce('credit_bill', 0, output_field=DecimalField(max_digits=18, decimal_places=2))),
            order_by=F('bill_no').asc(),
        )
    )
    
    pagination = paginate_queryset(cgbills, request)
    
    return render(request, 'seed_growers/payment/bill_date_search.html', {
        'from_date': from_date,
        'to_date': to_date,
        'search': search,
        'cgbills': pagination['page_obj'].object_list,
        'page_obj': pagination['page_obj'],
        'per_page': pagination['per_page'],
        'rows_per_page': pagination['rows_per_page'],
        'totals': totals,
        'total_credit': total_credit,
        'total_debt': total_debt,
        'dues': dues,
    })


@login_required
def cgbill_total_bill(request):
    """Get total bill summary by grower."""
    ctx = get_company_context(request)
    
    cgbills = CgBill.objects.filter(
        cc_ID__catagory=GROWER_CATEGORY,
        com_id=ctx['com_id'],
        byear=ctx['byear'],
    ).order_by('cc_ID__LName')
    
    # Subquery for total inputs
    total_inputs_subquery = ComProductDelivery.objects.filter(
        landlord_id=OuterRef('cc_ID'),
        byear=ctx['byear'],
    ).values('landlord_id').annotate(total=Sum('amount')).values('total')
    
    # Group by grower
    landlord_totals_query = cgbills.values('cc_ID', 'cc_ID__FName', 'cc_ID__LName').annotate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
        total_inputs=Coalesce(
            Subquery(total_inputs_subquery, output_field=DecimalField(max_digits=12, decimal_places=2)),
            Value(0, output_field=DecimalField(max_digits=12, decimal_places=2))
        ),
        bill_count=Count('bill_no'),
    ).order_by('cc_ID__LName')
    
    # Calculate derived fields in Python
    landlord_totals = list(landlord_totals_query)
    for item in landlord_totals:
        total_debt = float(item.get('total_debt') or 0)
        total_credit = float(item.get('total_credit') or 0)
        total_inputs = float(item.get('total_inputs') or 0)
        item['total_due'] = total_debt - (total_credit + total_inputs)
        item['credit_bill_percentage'] = ((total_credit + total_inputs) * 100.0 / total_debt) if total_debt else 0.0
    
    # Grand totals
    grand_totals_raw = cgbills.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
    )
    total_debt = float(grand_totals_raw['total_debt'] or 0)
    total_credit = float(grand_totals_raw['total_credit'] or 0)
    
    total_inputs = float(
        ComProductDelivery.objects.filter(
            landlord__catagory=GROWER_CATEGORY,
            landlord__com_id=ctx['com_id'],
            byear=ctx['byear'],
        ).aggregate(total=Sum('amount'))['total'] or 0
    )
    
    credit_bill_percentage = ((total_credit + total_inputs) * 100.0 / total_debt) if total_debt else 0.0
    
    return render(request, 'seed_growers/payment/cgbill_total_bill.html', {
        'total_growers': len(landlord_totals),
        'landlord_totals': landlord_totals,
        'grand_totals': {
            'total_debt': total_debt,
            'total_credit': total_credit,
            'credit_bill_percentage': credit_bill_percentage,
        },
        'grand_total_due': total_debt - (total_credit + total_inputs),
        'total_inputs': total_inputs,
    })


# ============================================================================
# SEED GROWER REPORT VIEW
# ============================================================================

def seed_grower_report(request):
    """Generate seed grower report."""
    user, created = UserProfile.objects.get_or_create(user=request.user)
    selected_byear = user.byear
    
    # Aggregate bills in one query
    bill_data = CgBill.objects.filter(byear=selected_byear).values('cc_ID').annotate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
    )
    bill_map = {row['cc_ID']: row for row in bill_data}
    
    # Aggregate deliveries in one query
    delivery_data = ComProductDelivery.objects.filter(byear=selected_byear).values('landlord').annotate(
        total_delivery_amount=Sum('amount')
    )
    delivery_map = {row['landlord']: row['total_delivery_amount'] for row in delivery_data}
    
    # Fetch growers
    growers = Landlord.objects.filter(catagory=GROWER_CATEGORY).order_by('LName', 'LLordID')
    
    # Build report
    report_data = []
    grand_debt = grand_credit = grand_due = grand_delivery = Decimal('0.00')
    
    for g in growers:
        bill = bill_map.get(g.pk, {})
        delivery = delivery_map.get(g.pk, Decimal('0.00'))
        
        total_debt = bill.get('total_debt') or Decimal('0.00')
        total_credit = bill.get('total_credit') or Decimal('0.00')
        total_delivery = delivery or Decimal('0.00')
        due = total_debt - (total_credit + total_delivery)
        credit_percent = ((total_credit + total_delivery) / total_debt * 100) if total_debt > 0 else 0
        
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
    
    grand_credit_percent = ((grand_credit + grand_delivery) / grand_debt * 100) if grand_debt > 0 else 0
    
    return render(request, 'seed_growers/reports/seed_grower_report.html', {
        'selected_byear': selected_byear,
        'report_data': report_data,
        'grand_debt': grand_debt,
        'grand_credit': grand_credit,
        'grand_due': grand_due,
        'grand_delivery': grand_delivery,
        'grand_credit_percent': round(grand_credit_percent, 2),
    })


# ============================================================================
# CG BANK VIEWS
# ============================================================================

@login_required
def cg_bank_list(request):
    """List CG banks."""
    search = request.GET.get('q', '').strip()
    banks = CGBank.objects.all().order_by('LLid')
    
    if search:
        banks = banks.filter(
            Q(BankName__icontains=search) |
            Q(AcNo__icontains=search) |
            Q(AcTitle__icontains=search)
        )
    
    paginator = Paginator(banks, 10)
    page_number = request.GET.get('page')
    banks_page = paginator.get_page(page_number)
    
    return render(request, 'seed_growers/cgbank/cg_bank_list.html', {
        'banks': banks_page,
        'search': search,
    })


@login_required
def cg_bank_add(request):
    """Add a CG bank."""
    if request.method == 'POST':
        form = CGBankForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('seed_growers:cg_bank_list')
    else:
        form = CGBankForm()
    return render(request, 'seed_growers/cgbank/cg_bank_form.html', {'form': form})


@login_required
def cg_bank_edit(request, pk):
    """Edit a CG bank."""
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
    """Delete a CG bank."""
    bank = get_object_or_404(CGBank, pk=pk)
    if request.method == 'POST':
        bank.delete()
        return redirect('seed_growers:cg_bank_list')
    return render(request, 'seed_growers/cgbank/cg_bank_confirm_delete.html', {'bank': bank})


# ============================================================================
# SEED PRODUCTION INFO VIEWS
# ============================================================================

@login_required
def seed_production_info_list(request):
    """List seed production information."""
    ctx = get_company_context(request)
    landlords = Landlord.objects.filter(com_id=ctx['com_id'], catagory_id=GROWER_CATEGORY)
    infos = SeedProductionInfo.objects.filter(person__in=landlords, byear=ctx['byear']).order_by('person__LName')
    
    return render(request, 'seed_growers/production/seed_production_info_list.html', {
        'infos': infos,
        'total_acre': infos.aggregate(total=Sum('land_acreage'))['total'] or 0,
        'total_row_quantity': infos.aggregate(total=Sum('row_quantity'))['total'] or 0,
        'avg_loss': infos.aggregate(total=Avg('grad_loss'))['total'] or 0,
        'total_quantity': infos.aggregate(total=Sum('quantity'))['total'] or 0,
        'total_price': infos.aggregate(total=Sum('total_price'))['total'] or 0,
    })


@login_required
def seed_production_info_add(request):
    """Add seed production information."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = SeedProductionInfoForm(request.POST, user=request.user)
        if form.is_valid():
            info = form.save(commit=False)
            info.created_by = ctx['login_emp']
            info.byear = ctx['byear']
            info.com_id = ctx['com_id']
            info.save()
            return redirect('seed_growers:seed_production_info_list')
    else:
        form = SeedProductionInfoForm(user=request.user)
    
    return render(request, 'seed_growers/production/seed_production_info_form.html', {
        'form': form,
        'is_edit': False,
    })


@login_required
def seed_production_info_edit(request, pk):
    """Edit seed production information."""
    info = get_object_or_404(SeedProductionInfo, pk=pk)
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = SeedProductionInfoForm(request.POST, instance=info, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.com_id = ctx['com_id']
            obj.byear = ctx['byear']
            if obj.created_by is None:
                obj.created_by = ctx['login_emp']
            obj.save()
            return redirect('seed_growers:seed_production_info_list')
    else:
        form = SeedProductionInfoForm(instance=info, user=request.user)
    
    return render(request, 'seed_growers/production/seed_production_info_form.html', {
        'form': form,
        'seed': info,
        'is_edit': True,
    })


@login_required
def seed_production_info_delete(request, pk):
    """Delete seed production information."""
    info = get_object_or_404(SeedProductionInfo, pk=pk)
    if request.method == 'POST':
        info.delete()
        return redirect('seed_growers:seed_production_info_list')
    return render(request, 'seed_growers/production/seed_production_info_confirm_delete.html', {'info': info})


@login_required
def sp_totalDue_bill(request):
    """Get total due bill for seed production."""
    ctx = get_company_context(request)
    landlords = Landlord.objects.filter(com_id=ctx['com_id'], catagory_id=GROWER_CATEGORY)
    infos = SeedProductionInfo.objects.filter(person__in=landlords, byear=ctx['byear']).order_by("person__LName")
    
    rows = []
    grand_inputs = grand_cash = grand_paid = grand_due = Decimal("0.00")
    
    for info in infos:
        landlord = info.person
        total_inputs = ComProductDelivery.objects.filter(landlord=landlord, byear=ctx['byear']).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        total_cash = CgBill.objects.filter(cc_ID=landlord, byear=ctx['byear']).aggregate(total=Sum("credit_bill"))["total"] or Decimal("0.00")
        total_paid = total_inputs + total_cash
        total_due = info.total_price - total_paid
        
        rows.append({
            "info": info,
            "inputs": total_inputs,
            "cash": total_cash,
            "paid": total_paid,
            "due": total_due,
        })
        
        grand_inputs += total_inputs
        grand_cash += total_cash
        grand_paid += total_paid
        grand_due += total_due
    
    return render(request, "seed_growers/production/sp_bill_due_info.html", {
        "byear": ctx['byear'],
        "rows": rows,
        "total_acre": infos.aggregate(total=Sum("land_acreage"))["total"] or 0,
        "total_row_quantity": infos.aggregate(total=Sum("row_quantity"))["total"] or 0,
        "avg_loss": infos.aggregate(total=Avg("grad_loss"))["total"] or 0,
        "total_quantity": infos.aggregate(total=Sum("quantity"))["total"] or 0,
        "total_price": infos.aggregate(total=Sum("total_price"))["total"] or 0,
        "total_inputs": grand_inputs,
        "total_cgbill": grand_cash,
        "total_paid_bill": grand_paid,
        "total_due_bill": grand_due,
    })


# ============================================================================
# SEED SEND TO SPPC VIEWS
# ============================================================================

@login_required
def seed_send_to_sppc(request):
    """Send seed to SPPC."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        try:
            cg = Landlord.objects.get(LLordID=request.POST.get('cc_list'))
            block = BlockName.objects.get(b_id=request.POST.get('bid'))
            
            SeedSendToSPPC.objects.create(
                cg_id=cg,
                block=block,
                voucher_no=request.POST.get('vno'),
                picture_file=request.FILES.get('img_file'),
                send_date=request.POST.get('adate'),
                variety_name=request.POST.get('HVN'),
                seed_weight=request.POST.get('sw'),
                seed_moisture=request.POST.get('sm'),
                truck_no=request.POST.get('TNO'),
                driver_mobile=request.POST.get('dm'),
                receiver_company=request.POST.get('rcom'),
                destination=request.POST.get('ds'),
                note=request.POST.get('note'),
                byear=ctx['byear'],
                com_id=ctx['com_id']
            )
            messages.success(request, "Seed successfully sent to SPPC.")
            return redirect('seed_growers:seed_send_to_sppc')
        except (Landlord.DoesNotExist, BlockName.DoesNotExist) as e:
            messages.error(request, f"Error: {e}")
        except Exception as e:
            messages.error(request, f"Error: {e}")
    
    return render(request, 'seed_growers/seed_transport/seed_send_to_sppc.html', {
        'blocks': BlockName.objects.all().order_by('b_id'),
        'varieties': HVariety.objects.all().order_by('variety_name'),
        'cg_list': Landlord.objects.filter(com_id=ctx['com_id'], catagory_id=GROWER_CATEGORY, status='ON').order_by('FName'),
    })





@login_required
def seed_send_to_sppc_list(request):
    """List seed sent to SPPC with search, date filter and pagination."""

    ctx = get_company_context(request)

    # ---------------------------------------------------------
    # Base QuerySet
    # ---------------------------------------------------------
    data = SeedSendToSPPC.objects.filter(
        com_id=ctx['com_id'],
        byear=ctx['byear']
    ).select_related(
        'cg_id'
    ).order_by('-id')

    # ---------------------------------------------------------
    # Search
    # ---------------------------------------------------------
    search = request.GET.get('search', '').strip()

    if search:
        data = data.filter(
            Q(voucher_no__icontains=search) |
            Q(block__icontains=search) |
            Q(variety_name__icontains=search) |
            Q(truck_no__icontains=search) |
            Q(receiver_company__icontains=search) |
            Q(destination__icontains=search) |
            Q(cg_id__LName__icontains=search) |
            Q(cg_id__LLordID__icontains=search) |
            Q(seed_weight__icontains=search)
        )

    # ---------------------------------------------------------
    # Date Filter
    # ---------------------------------------------------------
    from_date = request.GET.get('from_date', '').strip()
    to_date = request.GET.get('to_date', '').strip()

    data = apply_date_filter_sppc(
        data,
        from_date,
        to_date
    )

    # ---------------------------------------------------------
    # Total Weight
    # ---------------------------------------------------------
    total_weight = (
        data.aggregate(total=Sum('seed_weight'))['total']
        or 0
    )

    # ---------------------------------------------------------
    # Rows Per Page
    # ---------------------------------------------------------
    try:
        per_page = int(request.GET.get('per_page', 10))
    except (TypeError, ValueError):
        per_page = 10

    allowed_per_page = [10, 25, 50, 100, 250]

    if per_page not in allowed_per_page:
        per_page = 10

    # ---------------------------------------------------------
    # Pagination
    # ---------------------------------------------------------
    paginator = Paginator(data, per_page)

    page_number = request.GET.get('page', 1)

    page_obj = paginator.get_page(page_number)

    # ---------------------------------------------------------
    # Context
    # ---------------------------------------------------------
    return render(
        request,
        'seed_growers/seed_transport/seed_send_to_sppc_list.html',
        {
            'data': page_obj,
            'search': search,
            'from_date': from_date,
            'to_date': to_date,
            'total_weight': total_weight,
            'per_page': per_page,
            'per_page_options': allowed_per_page,
        }
    )

@login_required
def seed_send_to_sppc_edit(request, id):
    """Edit seed sent to SPPC."""
    obj = get_object_or_404(SeedSendToSPPC, id=id)
    ctx = get_company_context(request)
    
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
    
    return render(request, 'seed_growers/seed_transport/seed_send_to_sppc_edit.html', {
        'seed': obj,
        'blocks': BlockName.objects.filter(com_id=ctx['com_id']),
        'varieties': HVariety.objects.filter(company=ctx['com_id']),
        'cg_list': Landlord.objects.filter(com_id=ctx['com_id'], catagory_id=GROWER_CATEGORY).order_by('LName'),
    })


@login_required
def seed_send_to_sppc_delete(request, id):
    """Delete seed sent to SPPC."""
    obj = get_object_or_404(SeedSendToSPPC, id=id)
    obj.delete()
    return redirect('seed_growers:seed_send_to_sppc_list')


# seed_growers/views.py




@login_required
def seed_send_to_sppc_chart(request):
    """
    Seed SPPC বার গ্রাফ ডেটা তৈরির জন্য view
    """
    ctx = get_company_context(request)
    
    # ============================================================
    # 1. YEARLY DATA (byear অনুযায়ী)
    # ============================================================
    yearly_data = (
        SeedSendToSPPC.objects
        .filter(com_id=ctx['com_id'])
        .values('byear__byear')
        .annotate(
            total_weight=Sum('seed_weight'),
            total_count=Count('id'),
            avg_weight=Avg('seed_weight')
        )
        .order_by('byear__byear')
    )
    
    # ============================================================
    # 2. MONTHLY DATA (send_date অনুযায়ী - বর্তমান byear এর জন্য)
    # ============================================================
    current_byear = ctx['byear']
    
    monthly_data = (
        SeedSendToSPPC.objects
        .filter(
            com_id=ctx['com_id'],
            byear=current_byear,
            send_date__isnull=False
        )
        .values('send_date__month')
        .annotate(
            total_weight=Sum('seed_weight'),
            total_count=Count('id')
        )
        .order_by('send_date__month')
    )
    
    # মাসের নামের জন্য mapping
    month_names = {
        1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun',
        7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'
    }
    
    # ============================================================
    # 3. DAILY DATA (শেষ 30 দিনের ডেটা)
    # ============================================================
    last_30_days = datetime.now().date() - timedelta(days=30)
    
    daily_data = (
        SeedSendToSPPC.objects
        .filter(
            com_id=ctx['com_id'],
            byear=current_byear,
            send_date__gte=last_30_days
        )
        .values('send_date')
        .annotate(
            total_weight=Sum('seed_weight')
        )
        .order_by('send_date')
    )
    
    # ============================================================
    # 4. GROWER-WISE DATA (cg_id অনুযায়ী)
    # ============================================================
    grower_data = (
        SeedSendToSPPC.objects
        .filter(
            com_id=ctx['com_id'],
            byear=current_byear,
            cg_id__isnull=False
        )
        .values('cg_id__LName', 'cg_id__LLordID')
        .annotate(
            total_weight=Sum('seed_weight'),
            total_count=Count('id')
        )
        .order_by('-total_weight')[:10]  # Top 10 growers
    )
    
    # ============================================================
    # 5. JSON DATA FOR CHARTS
    # ============================================================
    
    # Yearly Chart Data
    yearly_labels = [item['byear__byear'] or 'N/A' for item in yearly_data]
    yearly_weights = [float(item['total_weight'] or 0) for item in yearly_data]
    yearly_counts = [item['total_count'] or 0 for item in yearly_data]
    
    # Monthly Chart Data
    monthly_labels = []
    monthly_weights = []
    monthly_counts = []
    
    # All months 1-12
    month_data_dict = {item['send_date__month']: item for item in monthly_data}
    
    for month in range(1, 13):
        monthly_labels.append(month_names.get(month, str(month)))
        if month in month_data_dict:
            monthly_weights.append(float(month_data_dict[month]['total_weight'] or 0))
            monthly_counts.append(month_data_dict[month]['total_count'] or 0)
        else:
            monthly_weights.append(0)
            monthly_counts.append(0)
    
    # Daily Chart Data (শেষ 30 দিন)
    daily_labels = [item['send_date'].strftime('%d-%b') for item in daily_data]
    daily_weights = [float(item['total_weight'] or 0) for item in daily_data]
    
    # Grower Chart Data
    grower_labels = []
    grower_weights = []
    for item in grower_data:
        name = item['cg_id__LName'] or item['cg_id__LLordID'] or 'Unknown'
        grower_labels.append(name)
        grower_weights.append(float(item['total_weight'] or 0))
    
    # ============================================================
    # 6. SUMMARY STATISTICS
    # ============================================================
    
    summary = SeedSendToSPPC.objects.filter(
        com_id=ctx['com_id'],
        byear=current_byear
    ).aggregate(
        total_weight=Sum('seed_weight'),
        total_shipments=Count('id'),
        avg_weight=Avg('seed_weight'),
        total_growers=Count('cg_id', distinct=True),
    )
    
    # ============================================================
    # 7. CONTEXT
    # ============================================================
    
    context = {
        # Yearly Data
        'yearly_labels': json.dumps(yearly_labels),
        'yearly_weights': json.dumps(yearly_weights),
        'yearly_counts': json.dumps(yearly_counts),
        
        # Monthly Data
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_weights': json.dumps(monthly_weights),
        'monthly_counts': json.dumps(monthly_counts),
        
        # Daily Data
        'daily_labels': json.dumps(daily_labels),
        'daily_weights': json.dumps(daily_weights),
        
        # Grower Data
        'grower_labels': json.dumps(grower_labels),
        'grower_weights': json.dumps(grower_weights),
        
        # Summary
        'summary': summary,
        'current_byear': current_byear,
        
        # Raw data for debugging
        'yearly_data': yearly_data,
        'monthly_data': monthly_data,
        'daily_data': daily_data,
        'grower_data': grower_data,
    }
    
    return render(request, 'seed_growers/charts/seed_sppc_chart.html', context)






# ============================================================================
# INVOICE SEARCH VIEW
# ============================================================================

@login_required
def invoice_search(request):
    """Search invoices by date range and text."""
    invoices = Invoice.objects.all().order_by('invoice_no')
    
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    search = request.GET.get('search')
    
    if from_date and to_date:
        invoices = invoices.filter(sfdate__range=[from_date, to_date])
    elif from_date:
        invoices = invoices.filter(sfdate__gte=from_date)
    elif to_date:
        invoices = invoices.filter(sfdate__lte=to_date)
    
    if search:
        invoices = invoices.filter(
            Q(invoice_no__icontains=search) |
            Q(customer_name__icontains=search)
        )
    
    totals = invoices.aggregate(
        total_amount=Sum('total_amount'),
        total_paid=Sum('paid_amount'),
        total_due=Sum('total_amount') - Sum('paid_amount')
    )
    
    return render(request, 'seed_growers/invoice/invoice_search.html', {
        'from_date': from_date,
        'to_date': to_date,
        'search': search,
        'invoices': invoices,
        'totals': totals,
    })


# ============================================================================
# DANGEROUS TOOLS VIEW
# ============================================================================

@login_required
def dangerous_tools(request):
    """Dangerous tools page for deleting table records."""
    app_models = apps.get_app_config('seed_growers').get_models()
    model_names = [model.__name__ for model in app_models]
    
    if request.method == 'POST':
        input_pin = request.POST.get("pin", "").strip()
        model_name = request.POST.get("model_name", "")
        
        # PIN check
        if not constant_time_compare(input_pin, str(settings.DANGEROUS_TOOLS_PIN)):
            messages.error(request, "❌ Wrong PIN! Action blocked.")
            return redirect('seed_growers:dangerous_tools')
        
        # Model check
        try:
            Model = apps.get_model('seed_growers', model_name)
        except LookupError:
            messages.error(request, "❌ Invalid model selected.")
            return redirect('seed_growers:dangerous_tools')
        
        # Auto backup
        backup_file = backup_table(Model)
        
        # Delete all records
        deleted_count, _ = Model.objects.all().delete()
        
        # Reset auto increment
        reset_auto_increment(Model._meta.db_table, Model)
        
        messages.warning(
            request,
            f"⚠️ Deleted {deleted_count} rows from {model_name}. Backup saved at: {backup_file}"
        )
        return redirect('seed_growers:dangerous_tools')
    
    return render(request, 'seed_growers/dangerous_tools.html', {
        'model_list': model_names,
    })


# ============================================================================
# EXPORT VIEWS (PDF, DOCX, EXCEL)
# ============================================================================

from django.db.models import (
    Sum,
    F,
    FloatField,
    ExpressionWrapper,
    Count,
)
from django.db.models.functions import NullIf


def total_cg_export_pdf(request):
    """Export CG bill summary to PDF."""

    # ------------------------------------------------------------------------
    # USER PROFILE / COMPANY INFORMATION
    # ------------------------------------------------------------------------
    profile = get_user_profile(request)

    user_com_id = profile.com_id
    user_byear = profile.byear

    user_company_name = (
        profile.com_id.cname
        if profile.com_id
        else "Company"
    )

    # ------------------------------------------------------------------------
    # GET CG BILLS
    # ------------------------------------------------------------------------
    cgbills = CgBill.objects.filter(
        cc_ID__catagory=GROWER_CATEGORY,
        com_id=user_com_id,
        byear=user_byear
    )

    # ------------------------------------------------------------------------
    # TOTALS BY SEED GROWER
    # ------------------------------------------------------------------------
    landlord_totals = (
        cgbills
        .values(
            'cc_ID',
            'cc_ID__LName'
        )
        .annotate(
            total_debt=Sum('debt_bill'),

            total_credit=Sum('credit_bill'),

            total_due=ExpressionWrapper(
                Sum('debt_bill') - Sum('credit_bill'),
                output_field=FloatField()
            ),

            # Prevent division by zero when total_debt = 0
            credit_bill_percentage=ExpressionWrapper(
                Sum('credit_bill') * 100.0
                / NullIf(Sum('debt_bill'), 0),
                output_field=FloatField()
            ),

            bill_count=Count('pk'),
        )
        .order_by('cc_ID__LName')
    )

    # ------------------------------------------------------------------------
    # GRAND TOTALS
    # ------------------------------------------------------------------------
    grand_totals = cgbills.aggregate(
        total_debt=Sum('debt_bill'),

        total_credit=Sum('credit_bill'),

        # Prevent division by zero when total_debt = 0
        total_credit_percentage=ExpressionWrapper(
            Sum('credit_bill') * 100.0
            / NullIf(Sum('debt_bill'), 0),
            output_field=FloatField()
        )
    )

    grand_total_debt = grand_totals['total_debt'] or 0
    grand_total_credit = grand_totals['total_credit'] or 0

    grand_total_due = (
        grand_total_debt - grand_total_credit
    )

    grand_total_percentage = (
        grand_totals['total_credit_percentage'] or 0
    )

    # ------------------------------------------------------------------------
    # PDF RESPONSE
    # ------------------------------------------------------------------------
    response = HttpResponse(
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        'attachment; filename=cg_bill_summary.pdf'
    )

    # ------------------------------------------------------------------------
    # PDF DOCUMENT
    # ------------------------------------------------------------------------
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

    # ------------------------------------------------------------------------
    # HEADER
    # ------------------------------------------------------------------------
    elements.append(
        Paragraph(
            f"<b>{user_company_name}</b>",
            styles['Title']
        )
    )

    elements.append(
        Paragraph(
            "CG Bills Summary Report",
            styles['Heading3']
        )
    )

    elements.append(
        Spacer(1, 10)
    )

    # ------------------------------------------------------------------------
    # TABLE HEADER
    # ------------------------------------------------------------------------
    data = [
        [
            "Seed Growers",
            "Bills",
            "Debt",
            "Credit",
            "Due",
            "Credit %"
        ]
    ]

    # ------------------------------------------------------------------------
    # ADD SEED GROWER TOTALS
    # ------------------------------------------------------------------------
    for l in landlord_totals:

        debt = l['total_debt'] or 0
        credit = l['total_credit'] or 0

        due = debt - credit

        percent = (
            l['credit_bill_percentage']
            or 0
        )

        grower_id = l['cc_ID'] or ''

        grower_name = (
            l['cc_ID__LName']
            or 'Unknown'
        )

        # Last 7 characters of grower ID
        grower_short_id = (
            grower_id[-7:]
            if grower_id
            else ''
        )

        data.append(
            [
                f"{grower_name} ({grower_short_id})",

                l['bill_count'] or 0,

                round(debt, 2),

                round(credit, 2),

                round(due, 2),

                f"{round(percent, 2)}%"
            ]
        )

    # ------------------------------------------------------------------------
    # GRAND TOTAL ROW
    # ------------------------------------------------------------------------
    data.append(
        [
            "GRAND TOTAL",

            "",

            round(grand_total_debt, 2),

            round(grand_total_credit, 2),

            round(grand_total_due, 2),

            f"{round(grand_total_percentage, 2)}%"
        ]
    )

    # ------------------------------------------------------------------------
    # CREATE TABLE
    # ------------------------------------------------------------------------
    table = Table(
        data,
        repeatRows=1
    )

    table.setStyle(
        TableStyle(
            [
                # Header
                (
                    'BACKGROUND',
                    (0, 0),
                    (-1, 0),
                    colors.darkblue
                ),

                (
                    'TEXTCOLOR',
                    (0, 0),
                    (-1, 0),
                    colors.whitesmoke
                ),

                (
                    'FONTNAME',
                    (0, 0),
                    (-1, 0),
                    'Helvetica-Bold'
                ),

                # Grid
                (
                    'GRID',
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.black
                ),

                # Alignment
                (
                    'ALIGN',
                    (1, 1),
                    (-1, -1),
                    'CENTER'
                ),

                # Grand total
                (
                    'BACKGROUND',
                    (0, -1),
                    (-1, -1),
                    colors.lightgrey
                ),

                (
                    'FONTNAME',
                    (0, -1),
                    (-1, -1),
                    'Helvetica-Bold'
                ),
            ]
        )
    )

    elements.append(table)

    # ------------------------------------------------------------------------
    # SIGNATURE
    # ------------------------------------------------------------------------
    elements.append(
        Spacer(1, 40)
    )

    elements.append(
        Paragraph(
            "__________________________",
            styles['Normal']
        )
    )

    elements.append(
        Paragraph(
            "Manager Approval Signature",
            styles['Normal']
        )
    )

    # ------------------------------------------------------------------------
    # FOOTER
    # ------------------------------------------------------------------------
    def footer(canvas, doc):

        canvas.saveState()

        canvas.setFont(
            'Helvetica',
            9
        )

        canvas.drawString(
            30,
            20,
            "Generated by system"
        )

        canvas.drawString(
            250,
            20,
            datetime.now().strftime(
                "%Y-%m-%d %H:%M"
            )
        )

        canvas.drawRightString(
            550,
            20,
            f"Page {canvas.getPageNumber()}"
        )

        canvas.restoreState()

    # ------------------------------------------------------------------------
    # BUILD PDF
    # ------------------------------------------------------------------------
    doc.build(
        elements,
        onFirstPage=footer,
        onLaterPages=footer
    )

    return response

# ============================================================================
# EXPORT VIEWS (WORD, EXCEL, PDF)
# ============================================================================

def export_cg_word(request, cg):
    """Export CG report to Word document."""

    if not cg:
        return HttpResponse(
            "CG not provided",
            status=400
        )

    # ------------------------------------------------------------------------
    # USER PROFILE
    # ------------------------------------------------------------------------
    profile = get_user_profile(request)

    user_com_id = profile.com_id
    user_byear = profile.byear

    # ------------------------------------------------------------------------
    # GET RECORDS
    # ------------------------------------------------------------------------
    records = (
        SeedSendToSPPC.objects
        .filter(
            com_id=user_com_id,
            byear=user_byear,
            cg_id=cg
        )
        .select_related('cg_id')
        .order_by('-id')
    )

    if not records.exists():
        return HttpResponse(
            "No records found.",
            status=404
        )

    # ------------------------------------------------------------------------
    # FIRST RECORD / CG INFORMATION
    # ------------------------------------------------------------------------
    first = records.first()

    cg_name = getattr(
        first.cg_id,
        "LName",
        ""
    )

    b_year = getattr(
        first,
        "byear",
        ""
    )

    # ------------------------------------------------------------------------
    # CREATE WORD DOCUMENT
    # ------------------------------------------------------------------------
    doc = Document()

    # ------------------------------------------------------------------------
    # HEADER WITH LOGO
    # ------------------------------------------------------------------------
    section = doc.sections[0]

    header = section.header

    header_table = header.add_table(
        rows=1,
        cols=2,
        width=Inches(6.5)
    )

    header_table.autofit = False

    # Logo
    logo_cell = header_table.cell(0, 0)

    logo_path = os.path.join(
        settings.BASE_DIR,
        "static/images/logo.png"
    )

    try:
        run = logo_cell.paragraphs[0].add_run()

        run.add_picture(
            logo_path,
            width=Inches(1.0)
        )

    except Exception:
        logo_cell.text = "LOGO"

    # Company title
    title_cell = header_table.cell(0, 1)

    p1 = title_cell.paragraphs[0]

    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER

    r1 = p1.add_run(
        "AGRI SEED COMPANY PVT. LTD.\n"
    )

    r1.bold = True
    r1.font.size = Pt(16)

    r2 = p1.add_run(
        "Quality Seeds for a Better Tomorrow"
    )

    r2.font.size = Pt(11)

    doc.add_paragraph("")

    # ------------------------------------------------------------------------
    # REPORT TITLE
    # ------------------------------------------------------------------------
    h = doc.add_heading(
        f"CG Report: {cg}",
        level=1
    )

    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph("")

    # ------------------------------------------------------------------------
    # META INFORMATION
    # ------------------------------------------------------------------------
    meta = doc.add_table(
        rows=2,
        cols=2
    )

    meta.style = "Table Grid"

    meta.cell(0, 0).text = "CG Name"
    meta.cell(0, 1).text = str(cg_name)

    meta.cell(1, 0).text = "B Year"
    meta.cell(1, 1).text = str(b_year)

    doc.add_paragraph("")

    # ------------------------------------------------------------------------
    # DATA TABLE
    # ------------------------------------------------------------------------
    data_table = doc.add_table(
        rows=1,
        cols=8
    )

    data_table.style = "Table Grid"

    hdr = data_table.rows[0].cells

    headers = [
        "Challan No",
        "Date",
        "Variety",
        "Weight",
        "Moisture",
        "Truck",
        "Receiver",
        "Destination"
    ]

    for index, header_text in enumerate(headers):
        hdr[index].text = header_text

    # ------------------------------------------------------------------------
    # ADD RECORDS
    # ------------------------------------------------------------------------
    for item in records:

        row = data_table.add_row().cells

        row[0].text = str(
            item.voucher_no or ""
        )

        row[1].text = str(
            item.send_date or ""
        )

        row[2].text = str(
            item.variety_name or ""
        )

        row[3].text = str(
            item.seed_weight or ""
        )

        row[4].text = str(
            item.seed_moisture or ""
        )

        row[5].text = str(
            item.truck_no or ""
        )

        row[6].text = str(
            item.receiver_company or ""
        )

        row[7].text = str(
            item.destination or ""
        )

    # ------------------------------------------------------------------------
    # SIGNATURE SECTION
    # ------------------------------------------------------------------------
    doc.add_paragraph("\n")

    sig = doc.add_table(
        rows=3,
        cols=2
    )

    # ------------------------------------------------------------------------
    # REMOVE SIGNATURE TABLE BORDERS
    # ------------------------------------------------------------------------
    sig.style = "Table Grid"

    tbl = sig._element
    tblPr = tbl.tblPr

    borders = OxmlElement('w:tblBorders')

    for edge in (
        'top',
        'left',
        'bottom',
        'right',
        'insideH',
        'insideV'
    ):
        element = OxmlElement(
            f'w:{edge}'
        )

        element.set(
            qn('w:val'),
            'nil'
        )

        borders.append(element)

    tblPr.append(borders)

    # ------------------------------------------------------------------------
    # SIGNATURE CONTENT
    # ------------------------------------------------------------------------
    sig.cell(
        0,
        0
    ).text = (
        f"CG: {cg_name}\n\n"
        "Signature: ____________"
    )

    sig.cell(
        0,
        1
    ).text = (
        "Authorized\n\n"
        "Signature: ____________"
    )

    merged_cell = sig.cell(
        1,
        0
    ).merge(
        sig.cell(1, 1)
    )

    merged_cell.text = (
        "Director, Sonali Agro Firm.\n\n"
        "Signature: ____________"
    )

    sig.cell(
        2,
        0
    ).text = "Date: ____________"

    sig.cell(
        2,
        1
    ).text = "Place: ____________"

    # ------------------------------------------------------------------------
    # WORD RESPONSE
    # ------------------------------------------------------------------------
    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        )
    )

    response["Content-Disposition"] = (
        f'attachment; filename="cg_report_{cg}.docx"'
    )

    doc.save(response)

    return response


# ============================================================================
# EXPORT SEED SEND DATA TO EXCEL
# ============================================================================

def export_seed_send_excel(request):
    """Export seed send data to Excel."""

    # ------------------------------------------------------------------------
    # USER PROFILE
    # ------------------------------------------------------------------------
    profile = get_user_profile(request)

    user_com_id = profile.com_id
    user_byear = profile.byear

    # ------------------------------------------------------------------------
    # EXPORT MODE
    # ------------------------------------------------------------------------
    mode = request.GET.get(
        'mode',
        'all'
    )

    # ------------------------------------------------------------------------
    # BASE QUERYSET
    # ------------------------------------------------------------------------
    base_qs = (
        SeedSendToSPPC.objects
        .filter(
            com_id=user_com_id,
            byear=user_byear
        )
        .select_related('cg_id')
        .order_by('-id')
    )

    # ------------------------------------------------------------------------
    # SEARCH
    # ------------------------------------------------------------------------
    search = request.GET.get(
        'search',
        ''
    ).strip()

    if search:
        base_qs = base_qs.filter(
            voucher_no__icontains=search
        )

    # ------------------------------------------------------------------------
    # PAGINATION / MODE
    # ------------------------------------------------------------------------
    if mode == 'page':

        try:
            page = int(
                request.GET.get(
                    'page',
                    1
                )
            )
        except (TypeError, ValueError):
            page = 1

        if page < 1:
            page = 1

        per_page = 10

        data = base_qs[
            (page - 1) * per_page:
            page * per_page
        ]

    else:
        # all / filtered
        data = base_qs

    # ------------------------------------------------------------------------
    # CREATE EXCEL WORKBOOK
    # ------------------------------------------------------------------------
    wb = openpyxl.Workbook()

    ws = wb.active

    ws.title = "Seed SPPC"

    # ------------------------------------------------------------------------
    # HEADER
    # ------------------------------------------------------------------------
    ws.append([
        "ID",
        "CG",
        "ChallanNo",
        "Block",
        "Date",
        "Variety",
        "Weight",
        "Moisture",
        "Truck",
        "Receiver",
        "Destination"
    ])

    # ------------------------------------------------------------------------
    # DATA
    # ------------------------------------------------------------------------
    for item in data:

        ws.append([
            item.id,

            (
                item.cg_id.LName
                if item.cg_id
                else ""
            ),

            item.voucher_no or "",

            item.block or "",

            str(
                item.send_date or ""
            ),

            item.variety_name or "",

            item.seed_weight or "",

            item.seed_moisture or "",

            item.truck_no or "",

            item.receiver_company or "",

            item.destination or ""
        ])

    # ------------------------------------------------------------------------
    # EXCEL RESPONSE
    # ------------------------------------------------------------------------
    response = HttpResponse(
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )

    response['Content-Disposition'] = (
        'attachment; filename=seed_send.xlsx'
    )

    wb.save(response)

    return response


# ============================================================================
# EXPORT SEED SEND DATA TO PDF
# ============================================================================

def export_seed_send_pdf(request):
    """Export seed send data to PDF."""

    # ------------------------------------------------------------------------
    # USER PROFILE
    # ------------------------------------------------------------------------
    profile = get_user_profile(request)

    user_com_id = profile.com_id
    user_byear = profile.byear

    # ------------------------------------------------------------------------
    # EXPORT MODE / SEARCH
    # ------------------------------------------------------------------------
    mode = request.GET.get(
        'mode',
        'all'
    )

    search = request.GET.get(
        'search',
        ''
    ).strip()

    # ------------------------------------------------------------------------
    # BASE QUERYSET
    # ------------------------------------------------------------------------
    data = (
        SeedSendToSPPC.objects
        .filter(
            com_id=user_com_id,
            byear=user_byear
        )
        .select_related('cg_id')
        .order_by('-id')
    )

    # ------------------------------------------------------------------------
    # SEARCH
    # ------------------------------------------------------------------------
    if search:
        data = data.filter(
            voucher_no__icontains=search
        )

    # ------------------------------------------------------------------------
    # PAGE MODE
    # ------------------------------------------------------------------------
    if mode == 'page':

        try:
            page = int(
                request.GET.get(
                    'page',
                    1
                )
            )
        except (TypeError, ValueError):
            page = 1

        if page < 1:
            page = 1

        per_page = 10

        data = data[
            (page - 1) * per_page:
            page * per_page
        ]

    # ------------------------------------------------------------------------
    # PDF RESPONSE
    # ------------------------------------------------------------------------
    response = HttpResponse(
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        'attachment; filename=seed_send.pdf'
    )

    # ------------------------------------------------------------------------
    # PDF DOCUMENT
    # ------------------------------------------------------------------------
    doc = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=20,
        leftMargin=20,
        topMargin=30,
        bottomMargin=30
    )

    # ------------------------------------------------------------------------
    # TABLE DATA
    # ------------------------------------------------------------------------
    table_data = [
        [
            "ID",
            "CG",
            "ChallanNo",
            "Block",
            "Date",
            "Weight"
        ]
    ]

    for item in data:

        table_data.append([
            item.id,

            (
                item.cg_id.LName
                if item.cg_id
                else ""
            ),

            item.voucher_no or "",

            item.block or "",

            str(
                item.send_date or ""
            ),

            str(
                item.seed_weight or ""
            )
        ])

    # ------------------------------------------------------------------------
    # PDF TABLE
    # ------------------------------------------------------------------------
    table = Table(
        table_data,
        repeatRows=1
    )

    table.setStyle(
        TableStyle([
            (
                'BACKGROUND',
                (0, 0),
                (-1, 0),
                colors.grey
            ),

            (
                'TEXTCOLOR',
                (0, 0),
                (-1, 0),
                colors.whitesmoke
            ),

            (
                'FONTNAME',
                (0, 0),
                (-1, 0),
                'Helvetica-Bold'
            ),

            (
                'GRID',
                (0, 0),
                (-1, -1),
                0.5,
                colors.black
            ),

            (
                'ALIGN',
                (0, 0),
                (-1, -1),
                'CENTER'
            ),

            (
                'VALIGN',
                (0, 0),
                (-1, -1),
                'MIDDLE'
            ),
        ])
    )

    # ------------------------------------------------------------------------
    # BUILD PDF
    # ------------------------------------------------------------------------
    doc.build([
        table
    ])

    return response



# seed_growers/views.py
from django.conf import settings
from django.core.mail import send_mail
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import CgBill
from .utils import send_cgbill_notification


@csrf_exempt
@require_POST
def notify_cgbill_change(request):
    """
    Manual endpoint to trigger a CgBill notification.
    POST params:
        bill_no  (required)
        action   (optional) 'inserted' | 'edited'  (default: 'edited')
    """
    bill_no = request.POST.get('bill_no')
    action = request.POST.get('action', 'edited').lower()

    if not bill_no:
        return JsonResponse({'status': 'error', 'message': 'bill_no is required'}, status=400)

    if action not in ('inserted', 'edited'):
        return JsonResponse({'status': 'error', 'message': "action must be 'inserted' or 'edited'"}, status=400)

    try:
        bill = CgBill.objects.get(pk=bill_no)
    except CgBill.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': f'CgBill {bill_no} not found'}, status=404)

    user = request.user.username if request.user.is_authenticated else 'Anonymous'

    try:
        send_cgbill_notification(action=action, instance=bill, user=user)
        return JsonResponse({'status': 'success', 'message': f'Notification sent for {bill_no}'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


def cgbill_today_summary(request):
    """
    Returns a JSON summary of CgBill records created/modified today.
    GET only.
    """
    today = timezone.localdate()

    # If you have an updated_at field, filter by it. Otherwise filter by sfdate.
    today_bills = CgBill.objects.filter(sfdate=today)

    data = {
        'date': str(today),
        'count': today_bills.count(),
        'bills': [
            {
                'bill_no': b.bill_no,
                'sfdate': str(b.sfdate),
                'landlord': str(b.cc_ID),
                'company': str(b.com_id),
                'debt_bill': str(b.debt_bill),
                'credit_bill': str(b.credit_bill),
                'rtime': b.rtime.strftime('%Y-%m-%d %H:%M:%S'),
            }
            for b in today_bills
        ],
    }
    return JsonResponse(data)


def test_email(request):
    """
    Quick test endpoint to verify email config works.
    Visit: /api/test-email/
    """
    try:
        send_mail(
            subject='[TEST] CgBill Notification System',
            message='If you received this, your email configuration is working correctly.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.NOTIFICATION_EMAIL],
            fail_silently=False,
        )
        return JsonResponse({'status': 'success', 'message': f'Test email sent to {settings.NOTIFICATION_EMAIL}'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)