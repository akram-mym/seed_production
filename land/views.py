from django.shortcuts import render

from account.models import Landlord, UserProfile
from land.models import Landmeasure
from land.utility import clean_phone_number, log_message_sent

# Create your views here.

def landlord_list(request): 
    profile =UserProfile.objects.get(user=request.user)
    
    
    # Logic to retrieve and display landlords
    landlords = Landlord.objects.filter(com_id=profile.com_id,category_id=2).order_by('LName')
    context = {
        'profile': profile,
        'landlords': landlords,
    } 
    return render(request, 'land/landlord_list.html',context)


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from account.models import Landlord, UserProfile
import requests
import json
from datetime import datetime
import logging

# Setup logger
logger = logging.getLogger(__name__)

@login_required
def send_message(request, pk):
    """
    Send message (email, SMS, WhatsApp) to a landlord
    """
    try:
        # Get user profile and landlord
        user_profile = UserProfile.objects.get(user=request.user)
        landlord = get_object_or_404(Landlord, pk=pk, com_id=user_profile.com_id)
        
        if request.method == 'POST':
            # Get form data
            message_type = request.POST.get('message_type', 'email')
            message_content = request.POST.get('message', '').strip()
            
            # Validate message
            if not message_content:
                messages.error(request, 'Please enter a message.')
                return redirect('account:landlord_detail', pk=pk)
            
            # Send message based on type
            success = False
            error_message = ""
            
            if message_type == 'email':
                success, error_message = send_email_message(
                    request, landlord, message_content, user_profile
                )
            elif message_type == 'sms':
                success, error_message = send_sms_message(
                    request, landlord, message_content, user_profile
                )
            elif message_type == 'whatsapp':
                success, error_message = send_whatsapp_message(
                    request, landlord, message_content, user_profile
                )
            
            # Handle result
            if success:
                # Log the message
                log_message_sent(
                    landlord=landlord,
                    user=request.user,
                    message_type=message_type,
                    message_content=message_content,
                    status='sent'
                )
                
                # Success message
                messages.success(
                    request, 
                    f'Message sent successfully to {landlord.FName} {landlord.LName} via {message_type.upper()}!'
                )
            else:
                # Log failure
                log_message_sent(
                    landlord=landlord,
                    user=request.user,
                    message_type=message_type,
                    message_content=message_content,
                    status='failed',
                    error=error_message
                )
                
                # Error message
                messages.error(
                    request, 
                    f'Failed to send message: {error_message}'
                )
            
            # Redirect back to landlord detail page
            return redirect('account:landlord_detail', pk=pk)
        
        else:
            # GET request - show message form
            context = {
                'landlord': landlord,
                'message_types': [
                    {'value': 'email', 'label': 'Email', 'icon': 'fas fa-envelope'},
                    {'value': 'sms', 'label': 'SMS', 'icon': 'fas fa-comment-sms'},
                    {'value': 'whatsapp', 'label': 'WhatsApp', 'icon': 'fab fa-whatsapp'},
                ]
            }
            return render(request, 'account/message_form.html', context)
    
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found.')
        return redirect('account:landlord_list')
    
    except Exception as e:
        logger.error(f"Error in send_message: {str(e)}", exc_info=True)
        messages.error(request, f'An error occurred: {str(e)}')
        return redirect('account:landlord_list')
    
    
    
def send_email_message(request, landlord, message_content, user_profile):
    """
    Send email message to landlord
    """
    try:
        if not landlord.Email:
            return False, "Landlord does not have an email address"
        
        # Get company info
        company = user_profile.com_id
        company_name = company.company_name if hasattr(company, 'company_name') else company.name
        company_email = getattr(company, 'email', settings.DEFAULT_FROM_EMAIL)
        
        # Prepare email content
        subject = f"Message from {company_name}"
        
        # Create HTML email
        html_content = render_to_string('account/emails/message_to_landlord.html', {
            'landlord': landlord,
            'message_content': message_content,
            'company': company,
            'company_name': company_name,
            'sent_date': datetime.now(),
            'user': request.user,
        })
        
        text_content = strip_tags(html_content)
        
        # Create email
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=f"{company_name} <{company_email}>",
            to=[landlord.Email],
            reply_to=[company_email],
        )
        
        email.attach_alternative(html_content, "text/html")
        
        # Send email
        email.send(fail_silently=False)
        
        logger.info(f"Email sent to {landlord.Email} (Landlord ID: {landlord.id})")
        return True, ""
        
    except Exception as e:
        logger.error(f"Failed to send email: {str(e)}", exc_info=True)
        return False, str(e)    
    
    
def send_sms_message(request, landlord, message_content, user_profile):
    """
    Send SMS message to landlord
    """
    try:
        # Check for mobile number
        phone_number = landlord.Mobile or landlord.Phone
        if not phone_number:
            return False, "Landlord does not have a phone number"
        
        # Clean phone number
        phone_number = clean_phone_number(phone_number)
        
        # Get SMS API configuration from settings
        sms_api_key = getattr(settings, 'SMS_API_KEY', None)
        sms_api_url = getattr(settings, 'SMS_API_URL', None)
        sms_sender_id = getattr(settings, 'SMS_SENDER_ID', 'RENTAL')
        
        if not sms_api_key or not sms_api_url:
            logger.warning("SMS API not configured")
            return False, "SMS service is not configured"
        
        # Prepare SMS data
        sms_data = {
            'to': phone_number,
            'message': message_content,
            'sender_id': sms_sender_id,
            'api_key': sms_api_key,
        }
        
        # Send SMS via API
        headers = {'Content-Type': 'application/json'}
        response = requests.post(sms_api_url, json=sms_data, headers=headers, timeout=30)
        
        if response.status_code == 200:
            response_data = response.json()
            
            # Check API response (adjust based on your SMS provider)
            if response_data.get('status') == 'success' or response_data.get('success'):
                logger.info(f"SMS sent to {phone_number} (Landlord ID: {landlord.id})")
                return True, ""
            else:
                error_msg = response_data.get('message', 'SMS sending failed')
                logger.error(f"SMS API error: {error_msg}")
                return False, error_msg
        else:
            logger.error(f"SMS API failed with status: {response.status_code}")
            return False, f"SMS service error: {response.status_code}"
            
    except requests.exceptions.Timeout:
        logger.error("SMS API timeout")
        return False, "SMS service timeout"
    
    except Exception as e:
        logger.error(f"Failed to send SMS: {str(e)}", exc_info=True)
        return False, str(e)
    
def send_whatsapp_message(request, landlord, message_content, user_profile):
    """
    Send WhatsApp message to landlord
    """
    try:
        # Check for mobile number
        phone_number = landlord.Mobile or landlord.Phone
        if not phone_number:
            return False, "Landlord does not have a phone number"
        
        # Clean phone number for WhatsApp (E.164 format)
        phone_number = clean_phone_number(phone_number)
        
        # Check if number has country code
        if not phone_number.startswith('+'):
            # Add default country code (adjust as needed)
            country_code = getattr(settings, 'DEFAULT_COUNTRY_CODE', '+91')
            phone_number = f"{country_code}{phone_number.lstrip('0')}"
        
        # Get WhatsApp API configuration
        whatsapp_api_url = getattr(settings, 'WHATSAPP_API_URL', None)
        whatsapp_api_token = getattr(settings, 'WHATSAPP_API_TOKEN', None)
        whatsapp_business_id = getattr(settings, 'WHATSAPP_BUSINESS_ID', None)
        
        if not whatsapp_api_url or not whatsapp_api_token:
            logger.warning("WhatsApp API not configured")
            return False, "WhatsApp service is not configured"
        
        # Get company info
        company = user_profile.com_id
        company_name = company.company_name if hasattr(company, 'company_name') else company.name
        
        # Create formatted message
        formatted_message = f"*{company_name}*\n\n{message_content}\n\n_This is an automated message. Please do not reply._"
        
        # Prepare WhatsApp data (adjust based on your WhatsApp provider)
        whatsapp_data = {
            'messaging_product': 'whatsapp',
            'recipient_type': 'individual',
            'to': phone_number,
            'type': 'text',
            'text': {
                'preview_url': False,
                'body': formatted_message
            }
        }
        
        # Send WhatsApp message
        headers = {
            'Authorization': f'Bearer {whatsapp_api_token}',
            'Content-Type': 'application/json'
        }
        
        response = requests.post(
            whatsapp_api_url,
            json=whatsapp_data,
            headers=headers,
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            logger.info(f"WhatsApp message sent to {phone_number} (Landlord ID: {landlord.id})")
            return True, ""
        else:
            error_data = response.json()
            error_msg = error_data.get('error', {}).get('message', 'WhatsApp sending failed')
            logger.error(f"WhatsApp API error: {error_msg}")
            return False, error_msg
            
    except requests.exceptions.Timeout:
        logger.error("WhatsApp API timeout")
        return False, "WhatsApp service timeout"
    
    except Exception as e:
        logger.error(f"Failed to send WhatsApp message: {str(e)}", exc_info=True)
        return False, str(e)   
    

#=========================================================
# Land Measurement Form Enhancements         
#=========================================================

def landmeasure_print(request, pk):
    land = get_object_or_404(Landmeasure, pk=pk)

    return render(request, 'land/landmeasure_print.html', {
        'land': land
    })

from django.shortcuts import get_object_or_404, render, redirect
from .models import Landmeasure
from .forms import LandOwnerBillForm, LandmeasureForm
from django.db.models import Sum

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Landmeasure, Landlord

@login_required
def land_measure_list(request):
    """
    Logged-in user এর company ও block অনুযায়ী
    land measurement list
    """

    # 🔹 Logged-in user profile
    user_profile = request.user.profile
    company = user_profile.com_id
    blockid = user_profile.blockid

    # 🔹 User block অনুযায়ী landlord list
    landlords = Landlord.objects.filter(
        com_id=company,
        b_id=blockid
    )

    # 🔹 Base queryset (company + block wise)
    measures = Landmeasure.objects.filter(
        com_id=company,
        landlord__in=landlords
    ).select_related('landlord').order_by('-measure_date')

    # 🔹 Optional landlord filter (GET)
    landlord_id = request.GET.get('landlord')
    if landlord_id:
        measures = measures.filter(landlord_id=landlord_id)

    context = {
        'measures': measures,
        'landlord_id': landlord_id,
        'landlords': landlords,   # dropdown/filter এর জন্য
    }

    return render(request, 'land/land_measure_list.html', context)
from django.db.models import Q
from django.db.models.functions import Right
@login_required
def plot_to_plot(request):
    """
    Logged-in user এর block অনুযায়ী
    landmeasure list দেখাবে
    """
    # 🔹 Logged-in user profile
    user_profile = request.user.profile
    company = user_profile.com_id
    bid = user_profile.blockid

    # 🔹 User block অনুযায়ী landlord list
    landlords = Landlord.objects.filter(
        com_id=company,
        category_id=2,
        b_id=bid   # আপনার view-এ 'b_id' না, db field 'blockid'
    )

    # 🔹 Landmeasure queryset
    measures = Landmeasure.objects.filter(
        com_id=company,
        landlord__in=landlords
    ).select_related('landlord').order_by('plot_no')
    
    query = request.GET.get('q', '')   

    if query:
        measures = measures.annotate(
            plot_last4=Right('plot_no', 4)
        ).filter(
            Q(plot_no__icontains=query) |          # full plot no
            Q(plot_last4__icontains=query) |       # last 4 digit
            Q(landlord__LName__icontains=query)    # landlord name
        )

    context = {
        'query' : query,
        'measures': measures
    }
    return render(request, 'land/plot_to_plot.html', context)

@login_required
def search_landlord_land(request):
    user_profile = request.user.profile
    company = user_profile.com_id
    blockid = str(user_profile.blockid)  # 🔹 make sure string

    landlord_id = request.GET.get('landlord')

    # 🔹 Landlord dropdown list
    landlords = Landlord.objects.filter(
        com_id=company,
        b_id=blockid,          # ✅ CharField filter
        category_id=2
    ).order_by('LName')

    # 🔹 Landmeasure list
    measures = Landmeasure.objects.filter(
        com_id=company,
        landlord__b_id=blockid   # ✅ FK join + CharField
    ).select_related('landlord').order_by('plot_no')

    # 🔹 Filter by landlord
    if landlord_id:
        measures = measures.filter(landlord_id=landlord_id)
        
    total_area_acres = measures.aggregate(
    total=Sum('area_acres')
    )['total'] or 0 
    
    
    context = {
        'landlords': landlords,
        'measures': measures,
        'selected_landlord': landlord_id,
        'total_area_acres': total_area_acres,
    }
    return render(request, 'land/search_landlord_land.html', context)

from django.db.models import F, Sum, DecimalField, ExpressionWrapper
@login_required
def search_landlord_land_bill(request):
    user_profile = request.user.profile
    company = user_profile.com_id
    blockid = str(user_profile.blockid)  # 🔹 make sure string
    perdecimal_rate = (user_profile.per_decimal or 0)
    landlord_id = request.GET.get('landlord')

    # 🔹 Landlord dropdown list
    landlords = Landlord.objects.filter(
        com_id=company,
        b_id=blockid,          # ✅ CharField filter
        category_id=2
    ).order_by('LName')

    # 🔹 Landmeasure list
    measures = Landmeasure.objects.filter(
        com_id=company,
        landlord__b_id=blockid   # ✅ FK join + CharField
    ).select_related('landlord').order_by('plot_no')

    # 🔹 Filter by landlord
    if landlord_id:
        measures = measures.filter(landlord_id=landlord_id)
        
    total_area_acres = measures.aggregate(
    total=Sum('area_acres') 
    )['total'] or 0 
    
    # perdecimal_rate is a Decimal or float
    expr = ExpressionWrapper(F('area_acres') * perdecimal_rate * 100, output_field=DecimalField())

    total_area_bill = measures.aggregate(
        total=Sum(expr)
    )['total'] or 0
        
    context = {
        'landlords': landlords,
        'measures': measures,
        'selected_landlord': landlord_id,
        'total_area_acres': total_area_acres,
        'total_area_bill': total_area_bill,
        'perdecimal_rate': perdecimal_rate,
    }
    return render(request, 'land/search_landlord_land_bill.html', context)


def landmeasure_detail(request, pk):
    
    # 🔹 Logged-in user profile
    user_profile = request.user.profile
    company = user_profile.com_id
    bid = user_profile.blockid
    
    landmeasure = get_object_or_404(Landmeasure, pk=pk, com_id=company)
    
    pass


def landmeasure_create(request):
    if request.method == 'POST':
        form = LandmeasureForm(request.POST, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.com_id = request.user.profile.com_id
            obj.save()
            return redirect('land:land_measure_list')
    else:
         form = LandmeasureForm(user=request.user)
    deci = Landmeasure.objects.filter(com_id=request.user.profile.com_id) 
    total_land = deci.aggregate(total=Sum('area_acres'))['total'] or 0   
    
    return render(request, 'land/landmeasure_form.html', 
                  {'form': form, 'deci': deci, 'total_land': total_land})




def landmeasure_update(request, pk):
    obj = get_object_or_404(Landmeasure, pk=pk)

    if request.method == 'POST':
        form = LandmeasureForm(request.POST, instance=obj, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('land:plot_to_plot')
    else:
        form = LandmeasureForm(
        request.POST or None,
        instance=obj,          # edit হলে
        user=request.user      # 🔴 MUST
    )

    return render(request, 'land/landmeasure_form.html', {
        'form': form,
        'is_edit': True,
        'object': obj
    })

#=========================================================
# Land Owner Bill Views
#=========================================================

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import LandOwnerBill, Landlord, Landmeasure, Byear
from .forms import LandOwnerBillForm
from django.db.models import Sum

# List all bills
@login_required
def land_owner_bill_list(request):
    user_profile = request.user.profile
    company = user_profile.com_id
    blockid = str(user_profile.blockid)

    landlord_id = request.GET.get('landlord')

    # Landlord dropdown
    landlords = Landlord.objects.filter(
        com_id=company,
        b_id=blockid,
        category_id=2
    ).order_by('LName')

    # Bills
    bills = LandOwnerBill.objects.filter(com_id=company)
    if landlord_id:
        bills = bills.filter(landlord_id=landlord_id)

    return render(request, 'land/land_owner_bill/list.html', {
        'bills': bills,
        'landlords': landlords,
        'selected_landlord': landlord_id,
    })

# Add or edit bill
@login_required
def land_owner_bill_form(request, pk=None):
    user_profile = request.user.profile
    company_id = user_profile.com_id
    blockid = str(user_profile.blockid)

    if pk:
        bill = get_object_or_404(LandOwnerBill, pk=pk)
    else:
        bill = None

    if request.method == 'POST':
        form = LandOwnerBillForm(request.POST, instance=bill, user=request.user)
        if form.is_valid():
            instance = form.save(commit=False)
            instance.com_id = company_id  # assign logged-in user's company
            instance.byear = blockid
            # If adding new bill, set created/updated
            import datetime
            now = datetime.datetime.now()
            if not bill:
                instance.created_at = now
            instance.updated_at = now

            instance.save()
            if bill:
                messages.success(request, "Bill updated successfully!")
            else:
                messages.success(request, "Bill added successfully!")
            return redirect('land:land_owner_bill_list')
    else:
        form = LandOwnerBillForm(instance=bill, user=request.user)

    return render(request, 'land/land_owner_bill/form.html', {'form': form})

# Delete bill
@login_required
def land_owner_bill_delete(request, pk):
    bill = get_object_or_404(LandOwnerBill, pk=pk)
    if request.method == 'POST':
        bill.delete()
        messages.success(request, "Bill deleted successfully!")
        return redirect('land:land_owner_bill_list')
    return render(request, 'land/land_owner_bill/confirm_delete.html', {'bill': bill})
