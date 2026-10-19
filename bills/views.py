# bills/views.py
"""
Views module for SBC Bill Analysis
Handles dashboard, API, exports, and detail pages
"""

import base64
import io
import logging
import math
from datetime import datetime
from typing import Dict, Any, Optional, Tuple

from django.db.models.aggregates import Avg, Count, Sum
from django.db.models.functions import ExtractYear, TruncDate, TruncMonth
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from matplotlib.style import context

from bills.utils.forms import BillAnalysisForm
from seedbuyer.models import SBCBill
from account.models import Byear, Landlord, UserProfile
from .utils.data_processor import BillDataProcessor
from .utils.chart_generator import ChartGenerator, generate_all_charts
from .utils.report_generator import ReportGenerator, create_report_data, generate_report_filename

# =============================================
# CONSTANTS
# =============================================

CATEGORY_ID = 3  # Landlord category ID
BENGOLI_MONTH_NAMES = {
    1: 'জানুয়ারি', 2: 'ফেব্রুয়ারি', 3: 'মার্চ',
    4: 'এপ্রিল', 5: 'মে', 6: 'জুন',
    7: 'জুলাই', 8: 'আগস্ট', 9: 'সেপ্টেম্বর',
    10: 'অক্টোবর', 11: 'নভেম্বর', 12: 'ডিসেম্বর'
}
ENGLISH_MONTH_NAMES = {
    1: 'January', 2: 'February', 3: 'March',
    4: 'April', 5: 'May', 6: 'June',
    7: 'July', 8: 'August', 9: 'September',
    10: 'October', 11: 'November', 12: 'December'
}
ROWS_PER_PAGE = [10, 25, 50, 100]
DEFAULT_PER_PAGE = 25

logger = logging.getLogger(__name__)


# =============================================
# HELPER FUNCTIONS
# =============================================

def get_user_profile(request) -> Optional[UserProfile]:
    """Get user profile."""
    try:
        return get_object_or_404(UserProfile, user=request.user)
    except:
        return None


def get_com_id(request) -> Optional[str]:
    """Get company ID from user profile."""
    profile = get_user_profile(request)
    return profile.com_id if profile else None


def get_month_name(month: int) -> str:
    """Get Bengali month name"""
    return BENGOLI_MONTH_NAMES.get(month, 'অজানা')


def get_english_month_name(month: int) -> str:
    """Get English month name"""
    return ENGLISH_MONTH_NAMES.get(month, 'Unknown')


def get_pagination_params(request) -> Tuple[int, int]:
    """Get pagination parameters from request."""
    per_page = request.GET.get('per_page', DEFAULT_PER_PAGE)
    try:
        per_page = int(per_page)
        if per_page not in ROWS_PER_PAGE:
            per_page = DEFAULT_PER_PAGE
    except (ValueError, TypeError):
        per_page = DEFAULT_PER_PAGE
    
    page = request.GET.get('page', 1)
    return per_page, page


def apply_filters(queryset, request, com_id: Optional[str] = None):
    """Apply filters from GET parameters."""
    if com_id:
        queryset = queryset.filter(com_id=com_id)
    
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    landlord_id = request.GET.get('landlord')
    byear_id = request.GET.get('byear')
    
    if start_date:
        queryset = queryset.filter(bill_date__gte=start_date)
    if end_date:
        queryset = queryset.filter(bill_date__lte=end_date)
    if landlord_id:
        queryset = queryset.filter(cc_ID_id=landlord_id)
    if byear_id:
        queryset = queryset.filter(byear_id=byear_id)
    
    return queryset


def get_filter_params(request) -> Dict[str, Any]:
    """Extract filter parameters from request."""
    return {
        'chart_type': request.GET.get('chart_type', 'bar'),
        'start_date': request.GET.get('start_date'),
        'end_date': request.GET.get('end_date'),
        'landlord_id': request.GET.get('landlord'),
        'byear_id': request.GET.get('byear'),
    }


def get_selected_landlord_info(landlord_id: Optional[str], com_id: Optional[str] = None) -> Tuple[Optional[str], Optional[str]]:
    """Get selected landlord name and ID."""
    if not landlord_id:
        return None, None
    
    try:
        queryset = Landlord.objects.filter(LLordID=landlord_id, catagory_id=CATEGORY_ID)
        if com_id:
            queryset = queryset.filter(com_id=com_id)
        landlord = queryset.first()
        if landlord:
            return landlord.LLordID, landlord.LName
        return None, None
    except Landlord.DoesNotExist:
        return None, None


def get_selected_byear_info(byear_id: Optional[str], com_id: Optional[str] = None) -> Optional[str]:
    """Get selected byear name."""
    if not byear_id:
        return None
    
    try:
        queryset = Byear.objects.filter(byear=byear_id)
        if com_id:
            queryset = queryset.filter(com_id=com_id)
        byear_obj = queryset.first()
        return byear_obj.byear if byear_obj else None
    except Byear.DoesNotExist:
        return None


def fig_to_base64(plt) -> str:
    """Convert matplotlib figure to Base64 string."""
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight')
    buffer.seek(0)
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def get_paginated_data(queryset, request):
    """Get paginated data from queryset."""
    per_page, page = get_pagination_params(request)
    paginator = Paginator(queryset, per_page)
    
    try:
        page_obj = paginator.page(page)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    return page_obj, paginator, per_page


# =============================================
# DASHBOARD VIEW
# =============================================

def dashboard(request):
    """
    Bill analysis dashboard view
    """
    com_id = get_com_id(request)
    params = get_filter_params(request)
    chart_type = params['chart_type']
    
    # Initialize form
    form = BillAnalysisForm(initial={
        'start_date': params['start_date'],
        'end_date': params['end_date'],
        'landlord': params['landlord_id'],
        'byear': params['byear_id'],
        'chart_type': chart_type
    })
    
    # Apply filters
    bills_qs = apply_filters(SBCBill.objects.all(), request, com_id)
    
    # Get summary statistics
    summary_stats = bills_qs.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill'),
        total_bills=Count('bill_no'),
        avg_credit=Avg('credit_bill'),
        avg_debt=Avg('debt_bill'),
    )
    
    total_debt = summary_stats['total_debt'] or 0
    total_credit = summary_stats['total_credit'] or 0
    total_bills = summary_stats['total_bills'] or 0
    avg_credit = summary_stats['avg_credit'] or 0
    avg_debt = summary_stats['avg_debt'] or 0
    net_balance = total_credit - total_debt
    
    # Get monthly data
    monthly_data = (
        bills_qs
        .annotate(month=TruncMonth('bill_date'))
        .values('month')
        .annotate(
            debt=Sum('debt_bill'),
            credit=Sum('credit_bill'),
            net=Sum('credit_bill') - Sum('debt_bill'),
            count=Count('bill_no')
        )
        .order_by('month')
    )
    
    # Get landlord data
    landlord_data = (
        bills_qs
        .values('cc_ID', 'cc_ID__FName', 'cc_ID__LName')
        .annotate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),
            bill_count=Count('bill_no')
        )
        .order_by('-total_debt')[:20]
    )
    
    # Get daily trend
    daily_trend = (
        bills_qs
        .annotate(day=TruncDate('bill_date'))
        .values('day')
        .annotate(total_debt=Sum('debt_bill'), total_credit=Sum('credit_bill'))
        .order_by('-day')[:30]
    )
    
    # Get yearly data
    yearly_data = (
        bills_qs
        .annotate(year=ExtractYear('bill_date'))
        .values('year')
        .annotate(total_debt=Sum('debt_bill'), total_credit=Sum('credit_bill'))
        .order_by('year')
    )
    
    # Get landlords list
    landlords = Landlord.objects.filter(catagory_id=CATEGORY_ID).order_by('LName')
    if com_id:
        landlords = landlords.filter(com_id=com_id)
    
    # Get selected info
    selected_landlord_id, selected_landlord_name = get_selected_landlord_info(params['landlord_id'], com_id)
    selected_byear = get_selected_byear_info(params['byear_id'], com_id)
    
    # Generate charts
    charts = generate_charts(
        monthly_data=list(monthly_data),
        daily_data=list(daily_trend),
        landlord_data=list(landlord_data),
        chart_type=chart_type
    )
    
    context = {
        'form': form,
        'filter_active': True,
        'chart_type': chart_type,
        
        # Summary
        'summary': {
            'total_debt': total_debt,
            'total_credit': total_credit,
            'total_bills': total_bills,
            'net_balance': net_balance,
        },
        'total_debt': total_debt,
        'total_credit': total_credit,
        'total_bills': total_bills,
        'avg_credit': avg_credit,
        'avg_debt': avg_debt,
        'net_balance': net_balance,
        
        # Data
        'monthly_data': monthly_data,
        'landlord_data': landlord_data,
        'daily_trend': daily_trend[:30],
        'yearly_data': yearly_data,
        'landlords': landlords,
        
        # Selected info
        'selected_landlord_id': selected_landlord_id,
        'selected_landlord_name': selected_landlord_name,
        'selected_byear': selected_byear,
        
        # Charts
        **charts,
    }
    
    return render(request, 'bills/analysis.html', context)


# =============================================
# CHART GENERATOR
# =============================================

def generate_charts(monthly_data, daily_data, landlord_data, chart_type='bar'):
    """
    Generate charts using matplotlib and return as Base64 strings
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    
    charts = {}
    
    # Monthly Chart
    if monthly_data:
        months = [str(d['month']) if d['month'] else 'Unknown' for d in monthly_data]
        credits = [float(d['credit'] or 0) for d in monthly_data]
        debits = [float(d['debt'] or 0) for d in monthly_data]
        
        plt.figure(figsize=(10, 5))
        plt.plot(months, credits, marker='o', label='Credit', color='#27ae60')
        plt.plot(months, debits, marker='s', label='Debt', color='#e74c3c')
        plt.title('Monthly Analysis')
        plt.legend()
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        charts['monthly_chart'] = fig_to_base64(plt)
        plt.close()
    
    # Daily Chart
    if daily_data:
        days = [str(d['day']) for d in daily_data]
        daily_credits = [float(d['total_credit'] or 0) for d in daily_data]
        daily_debits = [float(d['total_debt'] or 0) for d in daily_data]
        
        plt.figure(figsize=(10, 5))
        plt.bar(days, daily_credits, label='Credit', color='#3498db')
        plt.bar(days, daily_debits, label='Debt', color='#e74c3c', bottom=daily_credits)
        plt.title('Daily Trend')
        plt.legend()
        plt.xticks(rotation=90)
        plt.tight_layout()
        
        charts['daily_chart'] = fig_to_base64(plt)
        plt.close()
    
    # Pie Chart
    if landlord_data:
        names = []
        debts = []
        
        for d in landlord_data[:5]:
            name = f"{d.get('cc_ID__FName', '')} {d.get('cc_ID__LName', '')}".strip()[:12] or 'Unknown'
            debt_val = d.get('total_debt') or 0
            
            try:
                val = float(debt_val)
                if math.isnan(val) or math.isinf(val):
                    val = 0.0
            except (TypeError, ValueError):
                val = 0.0
                
            names.append(name)
            debts.append(val)
        
        if sum(debts) > 0:
            plt.figure(figsize=(6, 6))
            plt.pie(debts, labels=names, autopct='%1.1f%%')
            plt.title('Landlord Debt Distribution')
            
            charts['pie_chart'] = fig_to_base64(plt)
            plt.close()
    
    return charts


def generate_pie_chart(total_credit, total_debt, month_name, year, selected_landlord=None):
    """Generate pie chart for monthly detail"""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    
    if total_credit == 0 and total_debt == 0:
        return None
    
    labels = ['ক্রেডিট', 'ডেবিট']
    values = [total_credit, total_debt]
    colors = ['#27ae60', '#e74c3c']
    
    plt.figure(figsize=(6, 6))
    plt.pie(values, labels=labels, autopct='%1.1f%%', colors=colors, startangle=90)
    
    title_text = f'{month_name} {year}'
    if selected_landlord:
        title_text += f' - {selected_landlord}'
    title_text += ' - আর্থিক অনুপাত'
    plt.title(title_text)
    
    chart_base64 = fig_to_base64(plt)
    plt.close()
    
    return chart_base64


def generate_monthly_chart(monthly_data, year):
    """Generate monthly analysis chart"""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    
    months = [str(d['month'].strftime('%b %Y')) if d['month'] else 'Unknown' for d in monthly_data]
    credits = [float(d['credit'] or 0) for d in monthly_data]
    debits = [float(d['debt'] or 0) for d in monthly_data]
    
    plt.figure(figsize=(10, 5))
    plt.plot(months, credits, marker='o', label='Credit', color='#27ae60')
    plt.plot(months, debits, marker='s', label='Debt', color='#e74c3c')
    plt.title(f'Monthly Analysis - {year}')
    plt.xlabel('Month')
    plt.ylabel('Amount')
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    chart_base64 = fig_to_base64(plt)
    plt.close()
    
    return chart_base64


# =============================================
# MONTHLY DETAIL VIEW
# =============================================

def monthly_detail_view(request, year, month, cc_id=None):
    """
    Display all bills for a specific month (year + month)
    Optional: filter by cc_id
    """
    try:
        com_id = get_com_id(request)
        
        bills = SBCBill.objects.filter(
            bill_date__year=year,
            bill_date__month=month
        )
        
        if com_id:
            bills = bills.filter(com_id=com_id)
        
        if cc_id:
            bills = bills.filter(cc_ID_id=cc_id)
        
        bills = bills.select_related('cc_ID').order_by('bill_date')
        
        # Summary (পুরো bills এর উপর, পেজিনেশনের আগে)
        summary = bills.aggregate(
            total_credit=Sum('credit_bill'),
            total_debt=Sum('debt_bill'),
            total_count=Count('bill_no')
        )
        total_credit = float(summary.get('total_credit', 0) or 0)
        total_debt = float(summary.get('total_debt', 0) or 0)
        net_balance = total_credit - total_debt
        bill_count = summary.get('total_count', 0)
        
        month_name = get_month_name(month)
        
        # Selected landlord info
        selected_landlord = None
        selected_landlord_id = None
        if cc_id:
            try:
                landlord_qs = Landlord.objects.filter(LLordID=cc_id)
                if com_id:
                    landlord_qs = landlord_qs.filter(com_id=com_id)
                landlord = landlord_qs.first()
                if landlord:
                    selected_landlord = landlord.LName
                    selected_landlord_id = landlord.LLordID
                    
                    selected_landlord_Address = landlord.Address if hasattr(landlord, 'Address') else None
                else:
                    selected_landlord = f"Landlord ID: {cc_id} (Not Found)"
            except Landlord.DoesNotExist:
                selected_landlord = f"Landlord ID: {cc_id} (Not Found)"
        
        # Chart
        chart_base64 = generate_pie_chart(total_credit, total_debt, month_name, year, selected_landlord)
        
        # Percentages
        total = total_credit + total_debt
        credit_percentage = (total_credit / total * 100) if total > 0 else 0
        debit_percentage = (total_debt / total * 100) if total > 0 else 0
        
        # Pagination
        page_obj, paginator, per_page = get_paginated_data(bills, request)
        
        context = {
            'year': year,
            'month': month,
            'month_name': month_name,
            'bills': page_obj,
            'page_obj': page_obj,
            'paginator': paginator,
            'per_page': per_page,
            'rows_per_page': ROWS_PER_PAGE,
            'total_credit': total_credit,
            'total_debt': total_debt,
            'net_balance': net_balance,
            'bill_count': bill_count,
            'chart': chart_base64,
            'selected_landlord': selected_landlord,
            'selected_landlord_id': selected_landlord_id,
            'credit_percentage': credit_percentage,
            'debit_percentage': debit_percentage,
            # ✅ যোগ করুন
            'selected_landlord_name': selected_landlord,  # Landlord এর নাম
            
            
        }
        
        return render(request, 'bills/monthly_detail.html', context)
        
    except Exception as e:
        logger.error(f"Monthly detail error: {str(e)}", exc_info=True)
        return HttpResponse(
            f"<h1>মাসিক বিস্তারিত লোড করতে সমস্যা</h1><p>{str(e)}</p>",
            status=500
        )


# =============================================
# EXPORT VIEWS
# =============================================

def monthly_detail_pdf(request, year, month, cc_id=None):
    """Generate PDF report for a specific month"""
    try:
        com_id = get_com_id(request)
        
        bills = SBCBill.objects.filter(bill_date__year=year, bill_date__month=month)
        if com_id:
            bills = bills.filter(com_id=com_id)
        if cc_id:
            bills = bills.filter(cc_ID_id=cc_id)
        bills = bills.select_related('cc_ID').order_by('bill_date')
        
        processor = BillDataProcessor(bills)
        report_gen = ReportGenerator()
        
        selected_landlord = None
        if cc_id:
            try:
                landlord_qs = Landlord.objects.filter(LLordID=cc_id)
                if com_id:
                    landlord_qs = landlord_qs.filter(com_id=com_id)
                landlord = landlord_qs.first()
                if landlord:
                    selected_landlord = landlord.LName
                else:
                    selected_landlord = f"Landlord ID: {cc_id}"
            except Landlord.DoesNotExist:
                selected_landlord = f"Landlord ID: {cc_id}"
        
        summary = processor.get_summary()
        month_name = get_month_name(month)
        
        report_data = {
            'summary': summary,
            'monthly': processor.get_monthly_data(),
            'landlords': list(processor.get_landlord_analysis())[:20],
            'year': year,
            'month': month,
            'month_name': month_name,
            'selected_landlord': selected_landlord,
            'cc_id': cc_id,
            'bills': bills,
            'bill_count': bills.count(),
            'total_credit': summary.get('total_credit', 0),
            'total_debt': summary.get('total_debt', 0),
            'net_balance': summary.get('net_balance', 0),
        }
        
        filename = f"Monthly_Statement_{month_name}_{year}"
        if selected_landlord:
            filename += f"_{selected_landlord}"
        filename += ".pdf"
        
        return report_gen.generate_pdf_report(report_data, filename)
        
    except Exception as e:
        logger.error(f"Monthly PDF export error: {str(e)}", exc_info=True)
        return HttpResponse(f"Error generating monthly PDF report: {e}", status=500)


def monthly_detail_excel(request, year, month, cc_id=None):
    """Generate Excel report for a specific month"""
    try:
        com_id = get_com_id(request)
        
        bills = SBCBill.objects.filter(bill_date__year=year, bill_date__month=month)
        if com_id:
            bills = bills.filter(com_id=com_id)
        if cc_id:
            bills = bills.filter(cc_ID_id=cc_id)
        bills = bills.order_by('bill_date')
        
        processor = BillDataProcessor(bills)
        report_gen = ReportGenerator()
        
        month_name = get_month_name(month)
        report_data = {
            'summary': processor.get_summary(),
            'monthly': processor.get_monthly_data(),
            'landlords': list(processor.get_landlord_analysis())[:20],
            'year': year,
            'month': month,
        }
        
        filename = f"Monthly_Statement_{month_name}_{year}.xlsx"
        return report_gen.generate_excel_report(report_data, filename)
        
    except Exception as e:
        logger.error(f"Monthly Excel export error: {str(e)}", exc_info=True)
        return HttpResponse(f"Error generating monthly Excel report: {e}", status=500)


def export_excel(request):
    """Export bill data to Excel file"""
    try:
        com_id = get_com_id(request)
        queryset = apply_filters(SBCBill.objects.all(), request, com_id)
        processor = BillDataProcessor(queryset)
        report_gen = ReportGenerator()
        
        report_data = {
            'summary': processor.get_summary(),
            'monthly': processor.get_monthly_data(),
            'landlords': list(processor.get_landlord_analysis()),
            'daily': processor.get_daily_trend(30),
            'yearly': processor.get_year_over_year(),
        }
        
        filename = f'bill_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        return report_gen.generate_excel_report(report_data, filename)
    
    except Exception as e:
        logger.error(f"Excel export error: {str(e)}", exc_info=True)
        return HttpResponse(f"Error generating Excel report: {e}", status=500)


def export_pdf(request):
    """Export bill data to PDF file"""
    try:
        com_id = get_com_id(request)
        queryset = apply_filters(SBCBill.objects.all(), request, com_id)
        processor = BillDataProcessor(queryset)
        report_gen = ReportGenerator()
        
        report_data = {
            'summary': processor.get_summary(),
            'monthly': processor.get_monthly_data(),
            'landlords': list(processor.get_landlord_analysis())[:20],
            'yearly': processor.get_year_over_year(),
        }
        
        filename = f'bill_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        return report_gen.generate_pdf_report(report_data, filename)
    
    except Exception as e:
        logger.error(f"PDF export error: {str(e)}", exc_info=True)
        return HttpResponse(f"Error generating PDF report: {e}", status=500)


# =============================================
# DETAIL VIEWS
# =============================================

def landlord_detail(request, landlord_id):
    """Detailed analysis for a specific landlord with pagination"""
    try:
        com_id = get_com_id(request)
        
        # Landlord খুঁজুন
        landlord_qs = Landlord.objects.filter(LLordID=landlord_id, catagory_id=CATEGORY_ID)
        if com_id:
            landlord_qs = landlord_qs.filter(com_id=com_id)
        landlord = get_object_or_404(landlord_qs)
        
        # Bills
        bills = SBCBill.objects.filter(cc_ID=landlord)
        if com_id:
            bills = bills.filter(com_id=com_id)
        bills = bills.select_related('cc_ID', 'entryperson', 'entryperson__com_id').order_by('-bill_date')

        processor = BillDataProcessor(bills)
        chart_gen = ChartGenerator()
        
        summary = processor.get_summary()
        monthly_data = processor.get_monthly_data()
        
        total_debt = float(summary.get('total_debt', 0))
        total_credit = float(summary.get('total_credit', 0))
        net_balance = total_debt - total_credit
        
        monthly_chart = chart_gen.create_monthly_chart(monthly_data, total_credit=total_credit)
        
        landlord_bill_summary = bills.aggregate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),
            bill_count=Count('bill_no')
        )
        
        # Pagination
        page_obj, paginator, per_page = get_paginated_data(bills, request)
        
        context = {
            'landlord': landlord,
            'summary': summary,
            'monthly_data': monthly_data,
            'bills': page_obj,
            'page_obj': page_obj,
            'paginator': paginator,
            'per_page': per_page,
            'rows_per_page': ROWS_PER_PAGE,
            'monthly_chart': monthly_chart,
            'total_bills': bills.count(),
            'total_debt': total_debt,
            'total_credit': total_credit,
            'net_balance': net_balance,
            'landlord_bill_summary': landlord_bill_summary,
        }
        
        return render(request, 'bills/landlord_detail.html', context)
    
    except Exception as e:
        logger.error(f"Landlord detail error: {str(e)}", exc_info=True)
        return HttpResponse(
            f"<h1>Error Loading Landlord Data</h1><p>{str(e)}</p>"
            f"<a href='/bills/analysis/'>Go Back to Dashboard</a>",
            status=500
        )


def bill_detail(request, bill_no):
    """Detailed view for a specific bill"""
    try:
        # 1. কম্পানি আইডি নিরাপদভাবে নেওয়া
        com_id = get_com_id(request)
        
        # 2. মূল বিল খোঁজা
        bill_qs = SBCBill.objects.filter(bill_no=bill_no)
        if com_id:
            bill_qs = bill_qs.filter(com_id=com_id)
        bill = get_object_or_404(bill_qs)
        
        # 3. সম্পর্কিত বিল খোঁজা (cc_ID চেক সহ)
        related_bills = SBCBill.objects.none()  # ডিফল্ট খালি QuerySet
        
        if hasattr(bill, 'cc_ID') and bill.cc_ID:
            related_bills = SBCBill.objects.filter(cc_ID=bill.cc_ID).exclude(bill_no=bill_no)
            if com_id:
                related_bills = related_bills.filter(com_id=com_id)
            related_bills = related_bills.order_by('-bill_date')[:10]
        
        # 4. সম্পর্কিত বিলের সারাংশ (সেফ ক্যালকুলেশন)
        related_summary = related_bills.aggregate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),
            total_count=Count('bill_no')
        ) if related_bills.exists() else {
            'total_debt': Decimal('0.00'),
            'total_credit': Decimal('0.00'),
            'total_count': 0
        }
        
        # 5. সম্পর্কিত বিলের কাউন্ট (পারফরম্যান্সের জন্য)
        related_count = related_bills.count() if related_bills.exists() else 0
        
        # 6. নিরাপদে Float কনভার্সন
        def safe_float(value, default=0.0):
            """নিরাপদে কোনো মানকে Float এ কনভার্ট করা"""
            if value is None:
                return default
            try:
                return float(value)
            except (TypeError, ValueError):
                return default
        
        # 7. মূল বিলের মান
        bill_debt = safe_float(bill.debt_bill)
        bill_credit = safe_float(bill.credit_bill)
        
        # 8. সম্পর্কিত বিলের মান
        related_debt = safe_float(related_summary.get('total_debt', 0))
        related_credit = safe_float(related_summary.get('total_credit', 0))
        
        # 9. কনটেক্সট প্রস্তুত করা
        context = {
            'bill': bill,
            'related_bills': related_bills,
            'landlord': getattr(bill, 'cc_ID', None),
            'related_summary': related_summary,
            'total_debt': bill_debt,
            'total_credit': bill_credit,
            'net_balance': bill_debt + bill_credit,  # নোট: ডেবিট + ক্রেডিট (ঋণাত্মক হলে নেট ব্যালেন্স)
            'related_count': related_count,
            'related_total_debt': related_debt,
            'related_total_credit': related_credit,
            'related_net_balance': related_debt + related_credit,
        }
        
        return render(request, 'bills/bill_detail.html', context)
    
    except SBCBill.DoesNotExist:
        logger.warning(f"Bill not found: {bill_no}")
        return render(request, 'bills/error.html', 
                     {'error': 'বিলটি পাওয়া যায়নি', 'bill_no': bill_no}, 
                     status=404)
    
    except Exception as e:
        logger.error(f"Bill detail error for {bill_no}: {str(e)}", exc_info=True)
        return render(request, 'bills/error.html', 
                     {'error': 'একটি ত্রুটি হয়েছে। অনুগ্রহ করে পরে আবার চেষ্টা করুন।', 
                      'bill_no': bill_no}, 
                     status=500)


def monthly_analysis(request, year):
    """Monthly analysis view for a specific year"""
    try:
        com_id = get_com_id(request)
        
        bills = SBCBill.objects.filter(bill_date__year=year)
        if com_id:
            bills = bills.filter(com_id=com_id)
        
        monthly_data = (
            bills
            .annotate(month=TruncMonth('bill_date'))
            .values('month')
            .annotate(
                debt=Sum('debt_bill'),
                credit=Sum('credit_bill'),
                net=Sum('credit_bill') - Sum('debt_bill'),
                count=Count('bill_no')
            )
            .order_by('month')
        )
        
        summary = bills.aggregate(
            total_credit=Sum('credit_bill'), 
            total_debt=Sum('debt_bill')
        )
        total_credit = float(summary.get('total_credit', 0) or 0)
        total_debt = float(summary.get('total_debt', 0) or 0)
        net_balance = total_credit - total_debt
        
        # Generate chart
        chart_base64 = generate_monthly_chart(monthly_data, year) if monthly_data else None
        
        context = {
            'year': year,
            'monthly_data': monthly_data,
            'chart': chart_base64,
            'summary': summary,
            'total_credit': total_credit,
            'total_debt': total_debt,
            'total_bills': bills.count(),
            'net_balance': net_balance,
        }
        
        return render(request, 'bills/monthly_analysis.html', context)
    
    except Exception as e:
        logger.error(f"Monthly analysis error: {str(e)}", exc_info=True)
        return HttpResponse(f"<h1>Error Loading Monthly Analysis</h1><p>{str(e)}</p>", status=500)


# =============================================
# API VIEW
# =============================================

def get_api_data(request):
    """JSON API endpoint for real-time data updates"""
    try:
        com_id = get_com_id(request)
        queryset = apply_filters(SBCBill.objects.all(), request, com_id)
        processor = BillDataProcessor(queryset)
        monthly_data = processor.get_monthly_data()
        
        return JsonResponse({
            'summary': processor.get_summary(),
            'monthly': monthly_data,
            'landlords': list(processor.get_landlord_analysis()),
            'total_bills': queryset.count(),
            'chart_data': {
                'labels': [d['month'] for d in monthly_data],
                'debt': [d['debt'] for d in monthly_data],
                'credit': [d['credit'] for d in monthly_data],
            }
        })
    
    except Exception as e:
        logger.error(f"API data error: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


# =============================================
# HEALTH CHECK
# =============================================

def health_check(request):
    """Simple health check endpoint"""
    return JsonResponse({
        'status': 'OK',
        'service': 'SBC Bill Analysis',
        'timestamp': datetime.now().isoformat(),
    })


# =============================================
# ERROR HANDLERS
# =============================================

def handler500(request, *args, **argv):
    """Custom 500 error handler"""
    return render(request, 'bills/error.html', {
        'error': 'Internal Server Error',
        'error_code': 500,
        'error_title': 'Server Error',
        'error_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }, status=500)


def handler404(request, *args, **argv):
    """Custom 404 error handler"""
    return render(request, 'bills/error.html', {
        'error': 'The page you requested could not be found',
        'error_code': 404,
        'error_title': 'Page Not Found',
        'error_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }, status=404)


def handler403(request, *args, **argv):
    """Custom 403 error handler"""
    return render(request, 'bills/error.html', {
        'error': 'You do not have permission to access this page',
        'error_code': 403,
        'error_title': 'Access Denied',
        'error_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }, status=403)



from decimal import Decimal

from django.shortcuts import render
from django.utils import timezone

from seedbuyer.models import SBCBill
from account.models import Company, Landlord, Byear



def monthly_report(request):
    today = timezone.now()

    # ---- Month (GET থেকে, না থাকলে চলতি মাস) ----
    try:
        month = int(request.GET.get("month", today.month))
        if not (1 <= month <= 12):
            month = today.month
    except (TypeError, ValueError):
        month = today.month

    customer_id = request.GET.get("customer") or None

    # ---- User-এর company (profile থেকে) ----
    com_id = get_com_id(request)

    # ---- User-এর byear (profile থেকে; না থাকলে company-র সর্বশেষ) ----
    profile = get_user_profile(request)
    byear = getattr(profile, "byear", None) if profile else None
    if byear is None and com_id:
        byear = Byear.objects.filter(com_id=com_id).order_by("-id").first()

    year = getattr(byear, "year", None) or today.year

    # ---- Bills queryset ----
    bills_qs = (
        SBCBill.objects
        .filter(bill_date__month=month)
        .select_related("cc_ID", "com_id")
        .order_by("cc_ID_id", "bill_date", "bill_no")
    )
    if byear is not None:
        bills_qs = bills_qs.filter(byear=byear)
    if com_id:
        bills_qs = bills_qs.filter(com_id=com_id)
    if customer_id:
        bills_qs = bills_qs.filter(cc_ID_id=customer_id)

    # ---- Customer অনুযায়ী গ্রুপিং + Cumulative Credit ----
    customers = {}
    for bill in bills_qs:
        cid = bill.cc_ID_id
        if cid not in customers:
            customers[cid] = {
                "customer": bill.cc_ID,
                "rows": [],
                "total_debit": Decimal("0"),
                "total_credit": Decimal("0"),
                "cumulative_credit": Decimal("0"),
            }
        grp = customers[cid]
        grp["cumulative_credit"] += bill.credit_bill
        grp["total_debit"]       += bill.debt_bill
        grp["total_credit"]      += bill.credit_bill
        grp["rows"].append({
            "bill": bill,
            "cumulative_credit": grp["cumulative_credit"],
        })

    company = Company.objects.filter(com_id=com_id).first() if com_id else None

    context = {
        "month": month,
        "year": year,
        "month_name": get_month_name(month),
        "total_bills": bills_qs.count(),
        "customers": list(customers.values()),
        "company": company,
        "landlords": Landlord.objects.filter(catagory_id=3),
        "selected_customer": customer_id,
        "signatures": ["Alifur Rahman", "Muhammad Akramuzzaman"],
    }
    return render(request, "bills/monthly_report.html", context)


from decimal import Decimal

from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum
from django.db.models.functions import TruncMonth

from account.models import Company, Landlord, Byear



MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def yearly_report(request):
    today = timezone.now()

    customer_id = request.GET.get("customer") or None
    com_id      = get_com_id(request)

    profile = get_user_profile(request)
    byear   = getattr(profile, "byear", None) if profile else None
    if byear is None and com_id:
        byear = Byear.objects.filter(com_id=com_id).order_by("-id").first()

    # ---- year নির্ধারণ ----
    year_param = request.GET.get("year")
    if year_param:
        try:
            year = int(year_param)
        except (TypeError, ValueError):
            year = getattr(byear, "year", None) or today.year
    else:
        year = getattr(byear, "year", None) or today.year

    # ---- Queryset: শুধু bill_date-এর ক্যালেন্ডার বছর দিয়ে ফিল্টার ----
    #      ⚠️ byear দিয়ে আর ফিল্টার করছি না — এটাই Bug ১ ও ২-এর সমাধান।
    bills_qs = SBCBill.objects.filter(bill_date__year=year)
    if com_id:
        bills_qs = bills_qs.filter(com_id=com_id)
    if customer_id:
        bills_qs = bills_qs.filter(cc_ID_id=customer_id)

    # ---- Monthly aggregate (year+month দুটোই একসাথে ধরা) ----
    monthly = (
        bills_qs
        .annotate(m=TruncMonth("bill_date"))
        .values("m")
        .annotate(total=Sum("credit_bill"))
        .order_by("m")
    )
    # key = পুরো date (year+month) → collision নেই
    monthly_map = {
        (row["m"].year, row["m"].month): (row["total"] or Decimal("0"))
        for row in monthly
        if row["m"] is not None
    }

    months_data = []
    cum = Decimal("0")
    for m in range(1, 13):
        amt = monthly_map.get((year, m), Decimal("0"))
        cum += amt
        months_data.append({
            "sl": m,
            "month_label": f"{MONTH_ABBR[m - 1]}{year}",
            "amount": amt,
            "cum_total": cum,
        })

    grand_total = cum

    # ---- Sanity check: সরাসরি aggregate-এর সাথে তুলনা ----
    direct_sum = bills_qs.aggregate(s=Sum("credit_bill"))["s"] or Decimal("0")
    # if direct_sum != grand_total:
    #     # কোনো বিলের bill_date null হলে এখানে ধরা পড়বে (তবে default থাকায় হওয়ার কথা নয়)
    #     print(f"[yearly_report] ⚠️ MISMATCH: direct_sum={direct_sum} "
    #           f"cum={grand_total} (diff={direct_sum - grand_total})")
    # print(f"[yearly_report] year={year} com_id={com_id} customer={customer_id} "
    #       f"count={bills_qs.count()} total={grand_total}")

    company = Company.objects.filter(com_id=com_id).first() if com_id else None

    context = {
        "year": year,
        "months_data": months_data,
        "grand_total": grand_total,
        "company": company,
        "landlords": Landlord.objects.filter(catagory_id=3),
        "selected_customer": customer_id,
        "signatures": ["Alifur Rahman", "Muhammad Akramuzzaman"],
    }
    return render(request, "bills/yearly_report.html", context)