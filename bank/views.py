from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from account.models import UserProfile
from .models import Bank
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
def bank_delete(request, pk):
    bank = get_object_or_404(Bank, pk=pk, com_id=request.user.profile.com_id)
    if request.method == 'POST':
        bank.delete()
        messages.success(request, "Bank deleted successfully.")
        return redirect('bank:bank_list')
    return render(request, 'bank/bank/bank_confirm_delete.html', {'bank': bank})
