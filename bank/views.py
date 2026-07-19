from urllib import request

from django.http import Http404, HttpResponse
from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from account.models import UserProfile
from .models import Bank, BankCheque
from .forms import BankForm

@login_required
def bank_list(request):
    user_com = request.user.profile.com_id
    banks = Bank.objects.filter(com_id=user_com)
    return render(request, 'bank/bank/bank_list.html', {'banks': banks})

@login_required
def bank_add(request):
    if request.method == 'POST':
        form = BankForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Bank created successfully.")
            return redirect('bank:bank_list')
    else:
        form = BankForm(user=request.user)
    return render(request, 'bank/bank/bank_form.html', {'form': form, 'title': 'Add Bank'})

@login_required
def bank_edit(request, pk):
    profile =get_object_or_404(UserProfile, user=request.user)
    bank = get_object_or_404(Bank, pk=pk, com_id=profile.com_id)
    if request.method == 'POST':
        form = BankForm(request.POST, instance=bank, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Bank updated successfully.")
            return redirect('bank:bank_list')
    else:
        form = BankForm(instance=bank, user=request.user)
    return render(request, 'bank/bank/bank_form.html', {'form': form, 'title': 'Edit Bank'})

@login_required
def bank_view_details(request, pk):
    user_profile = request.user.profile
    user_com = user_profile.com_id
    """
    View to display detailed information of a specific bank
    """
    # Get the bank object or return 404
    bank = get_object_or_404(Bank, pk=pk, com_id=user_com)
    
    context = {
        'bank': bank,
        'title': f'Bank Details - {bank.bank_name}'
    }
    return render(request, 'bank/bank/bank_view_details.html', context)

@login_required
def bank_delete(request, pk):
    bank = get_object_or_404(Bank, pk=pk, com_id=request.user.profile.com_id)
    if request.method == 'POST':
        bank.delete()
        messages.success(request, "Bank deleted successfully.")
        return redirect('bank:bank_list')
    return render(request, 'bank/bank/bank_confirm_delete.html', {'bank': bank})


# @login_required
# def cheque_list(request):
#     user_profile = request.user.profile
#     user_com = user_profile.com_id
    
#     cheques = BankCheque.objects.filter(bank__com_id=user_com)
    
#     return render(request, 'bank/bank/cheque_list.html', {'cheques': cheques})
    

@login_required
def generate_cheques(request):
    user_profile = request.user.profile
    user_com = user_profile.com_id
    user_logid = user_profile.login_emp

    banks = Bank.objects.filter(com_id=user_com)

    if request.method == "POST":
        bank_id = request.POST.get("bank_id")
        prefix = request.POST.get("prefix").upper()
        start_number = int(request.POST.get("start_number"))
        end_number = int(request.POST.get("end_number"))

        # ✅ Bank instance বের করা
        try:
            bank = Bank.objects.get(id=bank_id, com_id=user_com)
        except Bank.DoesNotExist:
            return HttpResponse("Invalid Bank Selected")

        # ✅ Validation
        if start_number > end_number:
            return render(request, "bank/bank/generate_cheque_no.html", {
                "banks": banks,
                "error": "Start number must be smaller than End number"
            })

        for number in range(start_number, end_number + 1):
            cheque_no = f"{prefix}-{number}"

            # Duplicate check (same bank + same cheque)
            if not BankCheque.objects.filter(
                bank=bank,
                cheque_no=cheque_no
            ).exists():

                BankCheque.objects.create(
                    bank=bank,              # ✅ এখন ঠিক আছে
                    cheque_no=cheque_no,
                    created_by=user_profile,
                    prefix=prefix
                )

        return redirect("bank:cheque_list")

    return render(request, "bank/bank/generate_cheque_no.html", {"banks": banks})
   
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from datetime import datetime, date
import json

import tempfile
from django.conf import settings

from .models import Bank, Cheque, Company

@login_required
def cheque_detail(request, pk):
    """
    Display detailed information of a specific cheque
    """
    # Get the cheque object with related bank and company
    cheque = get_object_or_404(
        Cheque.objects.select_related('bank', 'bank__com_id'), 
        pk=pk, 
        bank__com_id=request.user.com_id
    )
    
    # Get cheque history/audit trail (if you have a history model)
    # cheque_history = ChequeHistory.objects.filter(cheque=cheque).order_by('-created_at')[:10]
    
    # Get related cheques from same bank and range
    related_cheques = Cheque.objects.filter(
        bank=cheque.bank,
        cheque_number__range=[
            str(int(cheque.cheque_number) - 5) if cheque.cheque_number.isdigit() else '',
            str(int(cheque.cheque_number) + 5) if cheque.cheque_number.isdigit() else ''
        ]
    ).exclude(pk=cheque.pk)[:10]
    
    # Calculate statistics for this bank
    bank_stats = Cheque.objects.filter(bank=cheque.bank).aggregate(
        total_cheques=Count('id'),
        used_cheques=Count('id', filter=Q(status='used')),
        available_cheques=Count('id', filter=Q(status='available')),
        total_amount=Sum('amount', filter=Q(status='used'))
    )
    
    context = {
        'cheque': cheque,
        'related_cheques': related_cheques,
        'bank_stats': bank_stats,
        'title': f'Cheque Details - {cheque.cheque_number}',
        'current_date': date.today(),
        # 'cheque_history': cheque_history,
    }
    
    return render(request, 'bank/cheque_detail.html', context)


@login_required
def cheque_edit(request, pk):
    """
    Edit cheque details
    """
    user_profile = request.user.profile
    user_com = user_profile.com_id
    cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=user_com)
    
    if request.method == 'POST':
        try:
            # Update cheque fields
            cheque.issued_to = request.POST.get('issued_to', cheque.issued_to)
            cheque.amount = request.POST.get('amount', cheque.amount)
            cheque.issue_date = request.POST.get('issue_date') or cheque.issue_date
            cheque.status = request.POST.get('status', cheque.status)
            cheque.notes = request.POST.get('notes', cheque.notes)
            
            # If status changed to 'used', set used date
            if cheque.status == 'used' and not cheque.used_date:
                cheque.used_date = date.today()
            
            cheque.save()
            
            messages.success(request, f'Cheque {cheque.cheque_number} updated successfully!')
            return redirect('bank:cheque_detail', pk=pk)
            
        except Exception as e:
            messages.error(request, f'Error updating cheque: {str(e)}')
    
    context = {
        'cheque': cheque,
        'title': f'Edit Cheque - {cheque.cheque_number}'
    }
    
    return render(request, 'bank/cheque/cheque_edit.html', context)



@login_required
def cheque_delete(request, pk):
    """
    Delete a cheque with confirmation
    """
    cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=request.user.com_id)
    
    if request.method == 'POST':
        try:
            cheque_number = cheque.cheque_number
            cheque.delete()
            messages.success(request, f'Cheque {cheque_number} deleted successfully!')
            return redirect('bank:cheque_list')
        except Exception as e:
            messages.error(request, f'Error deleting cheque: {str(e)}')
            return redirect('bank:cheque_detail', pk=pk)
    
    context = {
        'cheque': cheque,
        'title': f'Delete Cheque - {cheque.cheque_number}'
    }
    
    return render(request, 'bank/cheque_confirm_delete.html', context)


@login_required
def cheque_mark_used(request, pk):
    """
    AJAX view to mark cheque as used
    """
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=request.user.com_id)
        
        try:
            data = json.loads(request.body)
            cheque.status = 'used'
            cheque.used_date = date.today()
            cheque.issued_to = data.get('issued_to', cheque.issued_to)
            cheque.amount = data.get('amount', cheque.amount)
            cheque.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Cheque {cheque.cheque_number} marked as used',
                'status': 'used',
                'used_date': cheque.used_date.strftime('%d %b %Y')
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=400)


@login_required
def cheque_bulk_action(request):
    """
    Handle bulk actions on cheques (delete, mark as used, etc.)
    """
    if request.method == 'POST':
        action = request.POST.get('action')
        cheque_ids = request.POST.getlist('cheque_ids')
        
        if not cheque_ids:
            messages.warning(request, 'No cheques selected')
            return redirect('bank:cheque_list')
        
        cheques = Cheque.objects.filter(pk__in=cheque_ids, bank__com_id=request.user.com_id)
        
        try:
            if action == 'delete':
                count = cheques.count()
                cheques.delete()
                messages.success(request, f'{count} cheque(s) deleted successfully!')
                
            elif action == 'mark_used':
                count = cheques.update(status='used', used_date=date.today())
                messages.success(request, f'{count} cheque(s) marked as used!')
                
            elif action == 'mark_available':
                count = cheques.update(status='available', used_date=None)
                messages.success(request, f'{count} cheque(s) marked as available!')
                
            elif action == 'export':
                # Redirect to export view with selected IDs
                return redirect(f"{reverse('bank:cheque_export')}?ids={','.join(cheque_ids)}")
                
        except Exception as e:
            messages.error(request, f'Error performing bulk action: {str(e)}')
    
    return redirect('bank:cheque_list')


@login_required
def cheque_history(request, pk):
    """
    View cheque history/audit trail
    """
    cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=request.user.com_id)
    
    # If you have a ChequeHistory model
    # history = ChequeHistory.objects.filter(cheque=cheque).order_by('-created_at')
    
    # For now, create mock history based on cheque fields
    history = []
    
    # Creation event
    if cheque.created_at:
        history.append({
            'date': cheque.created_at,
            'action': 'Created',
            'user': 'System',
            'details': f'Cheque {cheque.cheque_number} was generated'
        })
    
    # Status change events (if tracked)
    if cheque.status == 'used' and cheque.used_date:
        history.append({
            'date': cheque.used_date,
            'action': 'Marked as Used',
            'user': request.user.username,
            'details': f'Issued to: {cheque.issued_to}, Amount: {cheque.amount}'
        })
    
    context = {
        'cheque': cheque,
        'history': sorted(history, key=lambda x: x['date'], reverse=True)
    }
    
    return render(request, 'bank/cheque_history.html', context)


@login_required
def cheque_export(request):
    """
    Export cheques to CSV/Excel
    """
    import csv
    from django.http import HttpResponse
    
    # Get selected cheque IDs
    cheque_ids = request.GET.get('ids', '').split(',')
    
    if cheque_ids and cheque_ids[0]:
        cheques = Cheque.objects.filter(pk__in=cheque_ids, bank__com_id=request.user.com_id)
    else:
        # Export all cheques (with optional filters)
        cheques = Cheque.objects.filter(bank__com_id=request.user.com_id)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="cheques_export_{date.today()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Cheque Number', 'Bank Name', 'Branch', 'Issue Date', 
        'Issued To', 'Amount', 'Status', 'Used Date', 'Notes'
    ])
    
    for cheque in cheques:
        writer.writerow([
            cheque.cheque_number,
            cheque.bank.bank_name,
            cheque.bank.branch or '',
            cheque.issue_date or '',
            cheque.issued_to or '',
            cheque.amount or '',
            cheque.status,
            cheque.used_date or '',
            cheque.notes or ''
        ])
    
    return response


@login_required
def cheque_verify(request, pk):
    """
    Verify cheque details (useful for cheque clearance)
    """
    cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=request.user.com_id)
    
    verification_data = {
        'cheque_number': cheque.cheque_number,
        'bank_name': cheque.bank.bank_name,
        'branch': cheque.bank.branch,
        'account_title': cheque.bank.ac_title,
        'account_number': cheque.bank.account_no,
        'status': cheque.status,
        'issue_date': cheque.issue_date,
        'issued_to': cheque.issued_to,
        'amount': cheque.amount,
        'is_valid': cheque.status == 'available',
        'verification_date': date.today(),
        'verified_by': request.user.username
    }
    
    if request.method == 'POST':
        # Log verification attempt
        messages.success(request, f'Cheque {cheque.cheque_number} verified successfully')
        return JsonResponse(verification_data)
    
    context = {
        'cheque': cheque,
        'verification': verification_data,
        'title': f'Verify Cheque - {cheque.cheque_number}'
    }
    
    return render(request, 'bank/cheque_verify.html', context)


@login_required
def cheque_stats(request):
    """
    View cheque statistics and analytics
    """
    company = request.user.com_id
    
    # Overall statistics
    total_stats = Cheque.objects.filter(bank__com_id=company).aggregate(
        total_cheques=Count('id'),
        used_cheques=Count('id', filter=Q(status='used')),
        available_cheques=Count('id', filter=Q(status='available')),
        total_amount=Sum('amount', filter=Q(status='used')),
        avg_amount=Sum('amount', filter=Q(status='used')) / Count('id', filter=Q(status='used')) if Count('id', filter=Q(status='used')) > 0 else 0
    )
    
    # Bank-wise statistics
    bank_stats = []
    for bank in Bank.objects.filter(com_id=company):
        stats = Cheque.objects.filter(bank=bank).aggregate(
            total=Count('id'),
            used=Count('id', filter=Q(status='used')),
            available=Count('id', filter=Q(status='available')),
            amount=Sum('amount', filter=Q(status='used'))
        )
        stats['bank_name'] = bank.bank_name
        stats['bank_id'] = bank.id
        bank_stats.append(stats)
    
    # Monthly trend (last 6 months)
    from django.db.models.functions import TruncMonth
    monthly_trend = Cheque.objects.filter(
        bank__com_id=company,
        created_at__gte=date.today() - timedelta(days=180)
    ).annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        count=Count('id'),
        used_count=Count('id', filter=Q(status='used'))
    ).order_by('month')
    
    context = {
        'total_stats': total_stats,
        'bank_stats': bank_stats,
        'monthly_trend': list(monthly_trend),
        'title': 'Cheque Statistics'
    }
    
    return render(request, 'bank/cheque_stats.html', context)


# Helper function to generate cheque number
def generate_cheque_number(bank_id, prefix='', start_number=1):
    """
    Generate next available cheque number
    """
    last_cheque = Cheque.objects.filter(
        bank_id=bank_id
    ).order_by('-cheque_number').first()
    
    if last_cheque and last_cheque.cheque_number.isdigit():
        next_number = int(last_cheque.cheque_number) + 1
    else:
        next_number = start_number
    
    if prefix:
        return f"{prefix}{next_number}"
    return str(next_number)


#--------------------------------------------------------------------------------
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.urls import reverse
import csv
import json
from datetime import timedelta

from .models import Cheque, Bank
from .forms import (
    ChequeForm, ChequeGenerationForm, ChequeSearchForm,
    ChequeBulkActionForm, ChequeVerificationForm
)

# ====================== CHEQUE LIST VIEW ======================

@login_required
def cheque_list(request):
    """
    Display list of cheques with filtering and pagination
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    search_form = ChequeSearchForm(request.GET or None, company=company)
    
    # Base queryset
    cheques = Cheque.objects.filter(bank__com_id=company).select_related('bank', 'created_by')
    
    # Apply filters
    if search_form.is_valid():
        data = search_form.cleaned_data
        
        if data.get('cheque_number'):
            cheques = cheques.filter(cheque_number__icontains=data['cheque_number'])
        
        if data.get('bank'):
            cheques = cheques.filter(bank=data['bank'])
        
        if data.get('status'):
            cheques = cheques.filter(status=data['status'])
        
        if data.get('date_from'):
            cheques = cheques.filter(issue_date__gte=data['date_from'])
        
        if data.get('date_to'):
            cheques = cheques.filter(issue_date__lte=data['date_to'])
        
        if data.get('amount_min'):
            cheques = cheques.filter(amount__gte=data['amount_min'])
        
        if data.get('amount_max'):
            cheques = cheques.filter(amount__lte=data['amount_max'])
    
    # Statistics
    total_cheques = cheques.count()
    used_cheques = cheques.filter(status='used').count()
    available_cheques = cheques.filter(status='available').count() 
    total_amount = cheques.filter(status='used').aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Pagination
    paginator = Paginator(cheques, 20)  # 20 cheques per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'total_cheques': total_cheques,
        'used_cheques': used_cheques,
        'available_cheques': available_cheques,
        'total_amount': total_amount,
        'title': 'Cheque Management',
        'cheques' : cheques,
    }
    
    return render(request, 'bank/cheque/cheque_list.html', context)


# ====================== CHEQUE DETAIL VIEW ======================

@login_required
def cheque_detail(request, pk):
    """
    Display detailed information of a specific cheque
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    cheque = get_object_or_404(
        Cheque.objects.select_related('bank', 'created_by'),
        pk=pk,
        bank__com_id=company
    )
    
    # Get related cheques from same bank
    related_cheques = Cheque.objects.filter(
        bank=cheque.bank
    ).exclude(pk=cheque.pk)[:5]
    
    # Bank statistics
    bank_stats = Cheque.objects.filter(bank=cheque.bank).aggregate(
        total=Count('id'),
        used=Count('id', filter=Q(status='used')),
        available=Count('id', filter=Q(status='available')),
        total_amount=Sum('amount', filter=Q(status='used'))
    )
    
    # Calculate days since issue
    days_since_issue = None
    if cheque.issue_date:
        days_since_issue = (timezone.now().date() - cheque.issue_date).days
    
    context = {
        'cheque': cheque,
        'related_cheques': related_cheques,
        'bank_stats': bank_stats,
        'days_since_issue': days_since_issue,
        'title': f'Cheque {cheque.cheque_number}',
    }
    
    return render(request, 'bank/cheque/cheque_detail.html', context)


# ====================== CHEQUE CREATE VIEW ======================

@login_required
def cheque_create(request):
    """
    Create a new cheque
    """
    user_profile = request.user.profile
    user_logid = user_profile.login_emp
    company = user_profile.com_id
    
    if request.method == 'POST':
        form = ChequeForm(request.POST, user=request.user, company=company)
        if form.is_valid():
            cheque = form.save(commit=False)
            cheque.created_by = request.user.profile
            cheque.save()
            
            messages.success(request, f'Cheque {cheque.cheque_number} created successfully!')
            return redirect('bank:cheque_detail', pk=cheque.pk)
    else:
        form = ChequeForm(user=request.user, company=company)
    
    context = {
        'form': form,
        'title': 'Create New Cheque',
        'submit_text': 'Create Cheque',
    }
    
    return render(request, 'bank/cheque/cheque_form.html', context)


# ====================== CHEQUE UPDATE VIEW ======================

@login_required
def cheque_update(request, pk):
    """
    Update an existing cheque
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=company)
    
    if request.method == 'POST':
        form = ChequeForm(request.POST, instance=cheque, user=request.user, company=company)
        if form.is_valid():
            cheque = form.save()
            messages.success(request, f'Cheque {cheque.cheque_number} updated successfully!')
            return redirect('bank:cheque_detail', pk=cheque.pk)
    else:
        form = ChequeForm(instance=cheque, user=request.user, company=company)
    
    context = {
        'form': form,
        'cheque': cheque,
        'title': f'Edit Cheque {cheque.cheque_number}',
        'submit_text': 'Update Cheque',
    }
    
    return render(request, 'bank/cheque/cheque_form.html', context)


# ====================== CHEQUE DELETE VIEW ======================

@login_required
def cheque_delete(request, pk):
    """
    Delete a cheque with confirmation
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=company)
    
    if request.method == 'POST':
        cheque_number = cheque.cheque_number
        cheque.delete()
        messages.success(request, f'Cheque {cheque_number} deleted successfully!')
        return redirect('bank:cheque_list')
    
    context = {
        'cheque': cheque,
        'title': f'Delete Cheque {cheque.cheque_number}',
    }
    
    return render(request, 'bank/cheque/cheque_confirm_delete.html', context)


# ====================== CHEQUE GENERATION VIEW ======================

@login_required
def cheque_generate(request):
    """
    Generate multiple cheques at once
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    
    if request.method == 'POST':
        form = ChequeGenerationForm(request.POST, company=company)
        if form.is_valid():
            data = form.cleaned_data
            bank = data['bank']
            prefix = data['prefix'] or ''
            start = data['start_number']
            end = data['end_number']
            issue_date = data['issue_date']
            status = data['status']
            
            # Generate cheques
            cheques_created = []
            for num in range(start, end + 1):
                cheque_number = f"{prefix}{num}"
                
                # Check if cheque number already exists
                if not Cheque.objects.filter(cheque_number=cheque_number).exists():
                    cheque = Cheque.objects.create(
                        cheque_number=cheque_number,
                        bank=bank,
                        issue_date=issue_date,
                        status=status,
                        created_by=request.user
                    )
                    cheques_created.append(cheque)
            
            count = len(cheques_created)
            messages.success(
                request, 
                f'Successfully generated {count} cheque(s) for {bank.bank_name}!'
            )
            
            if count > 0:
                return redirect('bank:cheque_list')
            else:
                messages.warning(request, 'No new cheques were created. All cheque numbers may already exist.')
    else:
        form = ChequeGenerationForm(company=company)
    
    context = {
        'form': form,
        'title': 'Generate Cheques',
        'banks': Bank.objects.filter(com_id=company),
    }
    
    return render(request, 'bank/cheque/cheque_generate.html', context)


# ====================== CHEQUE STATUS UPDATE ======================

@login_required
def cheque_update_status(request, pk):
    """
    AJAX view to update cheque status
    """
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        user_profile = request.user.profile
        company = user_profile.com_id
        cheque = get_object_or_404(Cheque, pk=pk, bank__com_id=company)
        
        try:
            data = json.loads(request.body)
            new_status = data.get('status')
            
            if new_status in dict(Cheque.STATUS_CHOICES).keys():
                cheque.status = new_status
                
                # Auto-set used_date if marking as used
                if new_status == 'used' and not cheque.used_date:
                    cheque.used_date = timezone.now().date()
                
                # Clear used_date if not used
                if new_status != 'used':
                    cheque.used_date = None
                
                # Update other fields if provided
                if data.get('issued_to'):
                    cheque.issued_to = data['issued_to']
                if data.get('amount'):
                    cheque.amount = data['amount']
                
                cheque.save()
                
                return JsonResponse({
                    'success': True,
                    'message': f'Cheque status updated to {cheque.get_status_display()}',
                    'status': cheque.status,
                    'used_date': cheque.used_date.strftime('%d %b %Y') if cheque.used_date else None
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Invalid status'
                }, status=400)
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=400)


# ====================== BULK ACTIONS ======================

@login_required
def cheque_bulk_action(request):
    """
    Handle bulk actions on cheques
    """
    if request.method == 'POST':
        form = ChequeBulkActionForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            cheque_ids = request.POST.getlist('cheque_ids')
            
            if not cheque_ids:
                messages.warning(request, 'No cheques selected')
                return redirect('bank:cheque_list')
            
            user_profile = request.user.profile
            company = user_profile.com_id
            cheques = Cheque.objects.filter(pk__in=cheque_ids, bank__com_id=company)
            count = cheques.count()
            
            try:
                if action == 'delete':
                    cheques.delete()
                    messages.success(request, f'{count} cheque(s) deleted successfully!')
                
                elif action == 'mark_used':
                    cheques.update(
                        status='used',
                        used_date=timezone.now().date()
                    )
                    messages.success(request, f'{count} cheque(s) marked as used!')
                
                elif action == 'mark_available':
                    cheques.update(status='available', used_date=None)
                    messages.success(request, f'{count} cheque(s) marked as available!')
                
                elif action == 'mark_cancelled':
                    cheques.update(status='cancelled', used_date=None)
                    messages.success(request, f'{count} cheque(s) marked as cancelled!')
                
                elif action == 'export':
                    # Redirect to export with selected IDs
                    ids_param = ','.join([str(id) for id in cheque_ids])
                    return redirect(f"{reverse('bank:cheque_export')}?ids={ids_param}")
                    
            except Exception as e:
                messages.error(request, f'Error performing bulk action: {str(e)}')
    
    return redirect('bank:cheque_list')


# ====================== CHEQUE EXPORT ======================

@login_required
def cheque_export(request):
    """
    Export cheques to CSV
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    
    # Get selected cheque IDs
    ids_param = request.GET.get('ids', '')
    if ids_param:
        cheque_ids = [int(id) for id in ids_param.split(',') if id.isdigit()]
        cheques = Cheque.objects.filter(pk__in=cheque_ids, bank__com_id=company)
    else:
        # Export all cheques if no IDs specified
        cheques = Cheque.objects.filter(bank__com_id=company)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="cheques_export_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Cheque Number', 'Bank Name', 'Branch', 'Issue Date',
        'Issued To', 'Amount', 'Status', 'Used Date', 'Notes', 'Created By', 'Created At'
    ])
    
    for cheque in cheques.select_related('bank', 'created_by'):
        writer.writerow([
            cheque.cheque_number,
            cheque.bank.bank_name,
            cheque.bank.branch or '',
            cheque.issue_date or '',
            cheque.issued_to or '',
            cheque.amount or '',
            cheque.get_status_display(),
            cheque.used_date or '',
            cheque.notes or '',
            cheque.created_by if cheque.created_by else '',
            cheque.created_at.strftime('%Y-%m-%d %H:%M:%S') if cheque.created_at else '',
        ])
    
    return response


# ====================== CHEQUE VERIFICATION ======================

@login_required
def cheque_verify(request):
    """
    Verify cheque details
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    result = None
    cheque = None
    
    if request.method == 'POST':
        form = ChequeVerificationForm(request.POST)
        if form.is_valid():
            cheque_number = form.cleaned_data['cheque_number']
            verify_amount = form.cleaned_data['amount']
            
            try:
                cheque = Cheque.objects.get(
                    cheque_number=cheque_number,
                    bank__com_id=company
                )
                
                # Verification logic
                is_valid = cheque.status == 'available'
                amount_matches = True
                if verify_amount and cheque.amount:
                    amount_matches = (cheque.amount == verify_amount)
                
                result = {
                    'found': True,
                    'cheque': cheque,
                    'is_valid': is_valid,
                    'amount_matches': amount_matches,
                    'message': ''
                }
                
                if not is_valid:
                    result['message'] = f'Cheque is {cheque.get_status_display()}'
                elif not amount_matches:
                    result['message'] = 'Amount does not match record'
                else:
                    result['message'] = 'Cheque is valid and ready for use'
                    
            except Cheque.DoesNotExist:
                result = {
                    'found': False,
                    'message': 'Cheque not found in records'
                }
    else:
        form = ChequeVerificationForm()
    
    context = {
        'form': form,
        'result': result,
        'cheque': cheque,
        'title': 'Verify Cheque',
    }
    
    return render(request, 'bank/cheque/cheque_verify.html', context)



@login_required
def cheque_print(request, cheque_no):
    """
    Print single cheque
    """

    try:
        user_profile = request.user.profile
        company = user_profile.com_id

        cheque = get_object_or_404(
            Cheque.objects.select_related('bank'),
            cheque_number=cheque_no,
            bank__com_id=company
        )

        context = {
            'cheque': cheque,
            'company': company,
            'title': f'Cheque Print - {cheque.cheque_number}',
        }

        return render(
            request,
            'bank/cheque/cheque_print.html',
            context
        )

    except Exception as e:
        raise Http404(f"Cheque not found: {str(e)}")

# ====================== CHEQUE STATISTICS ======================

@login_required
def cheque_statistics(request):
    """
    Display cheque statistics and analytics
    """
    user_profile = request.user.profile
    company = user_profile.com_id
    today = timezone.now().date()
    
    # Overall statistics
    overall = Cheque.objects.filter(bank__com_id=company).aggregate(
        total=Count('id'),
        used=Count('id', filter=Q(status='used')),
        available=Count('id', filter=Q(status='available')),
        cancelled=Count('id', filter=Q(status='cancelled')),        
        total_amount=Sum('amount', filter=Q(status='used')),
    )
    
    # Bank-wise statistics
    bank_stats = []
    for bank in Bank.objects.filter(com_id=company):
        stats = Cheque.objects.filter(bank=bank).aggregate(
            total=Count('id'),
            used=Count('id', filter=Q(status='used')),
            available=Count('id', filter=Q(status='available')),
            amount=Sum('amount', filter=Q(status='used')),
        )
        stats['bank_name'] = bank.bank_name
        stats['bank_id'] = bank.id
        bank_stats.append(stats)
    
    # Monthly trend (last 6 months)
    six_months_ago = today - timedelta(days=180)
    monthly_data = []
    
    for i in range(6):
        month_start = today.replace(day=1) - timedelta(days=30*i)
        month_end = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        
        month_stats = Cheque.objects.filter(
            bank__com_id=company,
            created_at__date__gte=month_start,
            created_at__date__lte=month_end
        ).aggregate(
            total=Count('id'),
            used=Count('id', filter=Q(status='used')),
        )
        
        monthly_data.append({
            'month': month_start.strftime('%b %Y'),
            'total': month_stats['total'],
            'used': month_stats['used'],
        })
    
    # Recent activity
    recent_activity = Cheque.objects.filter(
        bank__com_id=company
    ).select_related('bank').order_by('-updated_at')[:10]
    
    context = {
        'overall': overall,
        'bank_stats': bank_stats,
        'monthly_data': list(reversed(monthly_data)),
        'recent_activity': recent_activity,
        'title': 'Cheque Statistics',
    }
    
    return render(request, 'bank/cheque/cheque_statistics.html', context)


#=============================TRANSACTION INFORMATION===================================
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from django.utils import timezone
from datetime import timedelta

from .models import Bank, Transaction


@login_required
def pro_bank_dashboard(request):

    user_profile = request.user.profile
    company = user_profile.com_id

    banks = Bank.objects.filter(com_id=company)

    bank_data = []

    total_credit = 0
    total_withdraw = 0

    highest_bank = None
    highest_balance = 0

    for bank in banks:

        credit = Transaction.objects.filter(
            bank=bank, type='credit'
        ).aggregate(total=Sum('amount'))['total'] or 0

        withdraw = Transaction.objects.filter(
            bank=bank, type='withdraw'
        ).aggregate(total=Sum('amount'))['total'] or 0

        balance = credit - withdraw

        if balance > highest_balance:
            highest_balance = balance
            highest_bank = bank.bank_name

        bank_data.append({
            'bank_name': bank.bank_name,
            'account_no': bank.account_no,
            'credit': float(credit),
            'withdraw': float(withdraw),
            'balance': float(balance),
        })

        total_credit += credit
        total_withdraw += withdraw

    net_balance = total_credit - total_withdraw

    # 📊 PIE DATA (Credit vs Withdraw)
    pie_data = {
        'credit': float(total_credit),
        'withdraw': float(total_withdraw),
    }

    # 📅 MONTHLY TREND (6 months)
    today = timezone.now().date()
    months = []
    credit_series = []
    withdraw_series = []

    for i in range(5, -1, -1):

        start = (today.replace(day=1) - timedelta(days=30*i))
        end = (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)

        credit = Transaction.objects.filter(
            bank__com_id=company,
            type='credit',
            created_at__date__gte=start,
            created_at__date__lte=end
        ).aggregate(total=Sum('amount'))['total'] or 0

        withdraw = Transaction.objects.filter(
            bank__com_id=company,
            type='withdraw',
            created_at__date__gte=start,
            created_at__date__lte=end
        ).aggregate(total=Sum('amount'))['total'] or 0

        months.append(start.strftime('%b'))
        credit_series.append(float(credit))
        withdraw_series.append(float(withdraw))

    context = {
        'bank_data': bank_data,

        # totals
        'total_credit': float(total_credit),
        'total_withdraw': float(total_withdraw),
        'net_balance': float(net_balance),

        # insights
        'highest_bank': highest_bank,

        # charts
        'pie_data': pie_data,
        'months': months,
        'credit_series': credit_series,
        'withdraw_series': withdraw_series,
    }

    return render(request, 'bank/bank/pro_dashboard.html', context)


from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import TransactionForm
from .models import Bank


@login_required
def transaction_create(request):

    user_profile = request.user.profile
    company = user_profile.com_id

    if request.method == 'POST':
        form = TransactionForm(request.POST)

        # 🔒 limit bank to company only
        form.fields['bank'].queryset = Bank.objects.filter(com_id=company)

        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.created_by = request.user
            transaction.save()

            return redirect('bank:transaction_list')

    else:
        form = TransactionForm()

        # 🔒 filter bank dropdown
        form.fields['bank'].queryset = Bank.objects.filter(com_id=company)

    return render(request, 'bank/transaction/transaction_form.html', {
        'form': form,
        'title': 'Create Transaction'
    })
    
from django.shortcuts import get_object_or_404


@login_required
def transaction_update(request, pk):

    user_profile = request.user.profile
    company = user_profile.com_id

    transaction = get_object_or_404(Transaction, pk=pk, bank__com_id=company)

    if request.method == 'POST':
        form = TransactionForm(request.POST, instance=transaction)

        form.fields['bank'].queryset = Bank.objects.filter(com_id=company)

        if form.is_valid():
            form.save()
            return redirect('bank:transaction_list')

    else:
        form = TransactionForm(instance=transaction)
        form.fields['bank'].queryset = Bank.objects.filter(com_id=company)

    return render(request, 'bank/transaction/transaction_form.html', {
        'form': form,
        'title': 'Update Transaction'
    })  
    
@login_required
def transaction_list(request):

    user_profile = request.user.profile
    company = user_profile.com_id

    transactions = Transaction.objects.filter(
        bank__com_id=company
    ).select_related('bank').order_by('-transaction_date')

    return render(request, 'bank/transaction/transaction_list.html', {
        'transactions': transactions,
        'title': 'Transaction List'
    })  

@login_required
def transaction_delete(request, pk):

    user_profile = request.user.profile
    company = user_profile.com_id

    transaction = get_object_or_404(
        Transaction,
        pk=pk,
        bank__com_id=company
    )

    if request.method == 'POST':
        transaction.delete()

        messages.success(
            request,
            'Transaction deleted successfully.'
        )

        return redirect('bank:transaction_list')

    return render(request, 'bank/transaction/transaction_delete.html', {
        'transaction': transaction,
        'title': 'Delete Transaction'
    })

    
from django.http import JsonResponse
from .models import Cheque


def load_cheques(request):
    
    bank_id = request.GET.get('bank_id')
    tx_type = request.GET.get('type')

    # 🔴 only withdraw uses cheques
    if tx_type != 'withdraw':
        return JsonResponse([], safe=False)

    cheques = Cheque.objects.filter(
        bank_id=bank_id,
        status='available'
    ).values(
        'id',
        'cheque_number',
        'issued_to',
        'amount'
    )

    return JsonResponse(list(cheques), safe=False)

from django.shortcuts import render
from .services import get_today_bank_summary


def dashboard_view(request):

    user_profile = request.user.profile
    company = user_profile.com_id

    today_bank_data = get_today_bank_summary(company)

    return render(request, "bank/bank/pro_dashboard.html", {
        "today_bank_data": today_bank_data
    })
    
# from django.db.models.functions import TruncDate

# today_bank_data = (
#     Bank.objects.filter(com_id=company)
#     .annotate(
#         total_credit=Sum(
#             'transactions__amount',
#             filter=Q(transactions__type='credit',
#                      transactions__transaction_date__date=today)
#         ),
#         total_withdraw=Sum(
#             'transactions__amount',
#             filter=Q(transactions__type='withdraw',
#                      transactions__transaction_date__date=today)
#         ),
#     )
# )