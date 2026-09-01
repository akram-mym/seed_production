
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password
from django.contrib.auth import authenticate
from django.http import HttpResponse
from django.views.generic.edit import CreateView

import random
import datetime
from datetime import date  

from account.forms import EmployeeInfoForm
from myapp.models import  Contact
from .forms import   HotelForm
# Create your views here.

from django.shortcuts import render

# myapp models

# account models
from account.models import Company, UserProfile, Employee_Info

from django.shortcuts import render

from account.models import Employee_Info,UserProfile
# def dashboard(request):
#     # Aggregate myapp data
#     # total_budget = Budget.objects.count()  # Uncomment if needed
#     total_company = Company.objects.count()
#     total_employee = Employee_Info.objects.count()

#     # Get user profile if authenticated
#     user_profile = None
#     if request.user.is_authenticated:
#         try:
#             user_profile = UserProfile.objects.get(user=request.user)
#         except UserProfile.DoesNotExist:
#             user_profile = None

#     context = {
#         # 'total_budget': total_budget,
#         'total_company': total_company,
#         'total_employee': total_employee,
#         'user_profile': user_profile,
#     }
#     return render(request, 'myapp/dashboard.html', context) 
    
    
def home(request):
    return render(request,'myapp/home.html')
   
def blogs(request):
        teacher = { 'tname': ['AB', 'BC', 'CA'] }
        return render(request,'myapp/blogs.html', context=teacher)
   
def about(request):
    return render(request,'myapp/about.html')
def production(request):
        year = '2022-23'  
        pyear = 'Boro'
        pyield = 4.75
        year = '2022-23'
        year = '2022-23'
        lenght1 = 'Amer sonar bangala ami tumay balobasi'       
        
        data = { 'y': year,
                'py': pyear, 
                'pyi': pyield,
                'l': lenght1
                }
        return render(request,'myapp/production.html', context=data)

from django.shortcuts import redirect
from django.contrib.auth import logout
from django.contrib import messages

def user_logout(request):
    """
    Logout the current user and redirect to login page
    """
    logout(request)  # Ends the user session
    messages.success(request, "You have successfully logged out.")
    return redirect('account:user_login')  # Redirect to login page

from django.shortcuts import render

def add(request):
    result = None
    error = None

    if request.method == "POST":
        try:
            val1 = int(request.POST.get('num1', 0))
            val2 = int(request.POST.get('num2', 0))
            result = val1 + val2
        except ValueError:
            error = "Please enter valid integers."

    return render(request, 'myapp/test.html', {
        'Result': result,
        'Error': error
    })

           
def contact(request):
        if request.method=="POST":
          name1 = request.POST['name'] 
          email2 = request.POST['email'] 
          des3 = request.POST['des']    
          values = Contact(name=name1, email=email2,des=des3)       
          values.save()
        
        return render(request,'myapp/contact.html')
   


def welcome(request):
        
        return render(request, 'myapp/welcome.html')

def Employee_Info1(request):
        
        if request.method =='POST':                
                emId1 = request.POST['em_Id']
                em_Name1 = request.POST['em_Name']
                em_Mobile1 = request.POST['em_Mobile']
                em_Salary1 = request.POST['em_Salary']
                em_Email1 = request.POST['em_Email']               
                em_Birth_Date1 = request.POST['em_Birth_Date']
                em_Desin1 = request.POST['em_Desin']
                em_Join_Date1 = request.POST['em_Join_Date']
                em_Dept1 = request.POST['em_Dept']
                com_Id1 = request.POST['com_Id'] 
                values = Employee_Info(em_Id=emId1,
                                       em_Name=em_Name1,
                                       em_Mobile=em_Mobile1,
                                       em_Salary=em_Salary1,
                                       em_Email=em_Email1,
                                       em_Birth_Date=em_Birth_Date1,
                                       em_Desin=em_Desin1,
                                       em_Join_Date=em_Join_Date1,
                                       em_Dept=em_Dept1,
                                       com_Id=com_Id1,                                      
                                       )   
                values.save()             
        return render(request,'myapp/Employee_Info_form.html')        





# Create your views here.


def hotel_image_view(request):
    if request.method == 'POST':
        form = HotelForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            return redirect('success')
    else:
        form = HotelForm()
    return render(request, 'myapp/hotel_image_form.html', {'form': form})


def success(request):
        return HttpResponse('successfully uploaded')


def company_entry(request):
        
        if request.method == 'POST':
                form = CompanyForm(request.POST,)
        form = CompanyForm()        
        return render(request,'myapp/company_entry.html', {'form': form})

def EmployeeInfo(request):
        if request.method == 'POST':
            form = EmployeeInfoForm(request.POST,)
        form = EmployeeInfoForm()         
        
        return render(request,'',{})
    
from django.shortcuts import render, redirect
from django.contrib import messages

from account.models import UserProfile



def forget_password(request):
    if request.method == "POST":
        email = request.POST.get("email")
        if not User.objects.filter(email=email).exists():
            messages.error(request, "No user found with this email!")
            return redirect("forget_password")
        
        # Generate OTP
        otp = random.randint(100000, 999999)
        request.session['reset_otp'] = otp
        request.session['reset_email'] = email
        
        # Send OTP via email
        send_mail(
            "Password Reset OTP",
            f"Your OTP for password reset is: {otp}",
            "noreply@yourwebsite.com",
            [email],
            fail_silently=False,
        )
        
        messages.success(request, "OTP sent to your email. Please check your inbox.")
        return redirect("verify_otp")
    
    return render(request, "myapp/forget_password.html")


# Verify OTP
def verify_otp(request):
    if request.method == "POST":
        input_otp = request.POST.get("otp")
        session_otp = str(request.session.get("reset_otp"))
        
        if input_otp == session_otp:
            messages.success(request, "OTP verified. You can now reset your password.")
            return redirect("reset_password")
        else:
            messages.error(request, "Invalid OTP. Try again!")
            return redirect("verify_otp")
    
    return render(request, "myapp/verify_otp.html")






# # Reset Password
def reset_password(request):
    if request.method == "POST":
        if not request.session.get("otp_verified"):
            messages.error(request, "Unauthorized action!")
            return redirect("forget_password")
        
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")
        email = request.session.get("reset_email")
        
        if new_password != confirm_password:
            messages.error(request, "Passwords do not match!")
            return redirect("reset_password")
        
        user = User.objects.get(email=email)
        user.set_password(new_password)
        user.save()
        
        # Clear session data
        request.session.pop("reset_otp", None)
        request.session.pop("reset_email", None)
        request.session.pop("otp_verified", None)
        
        messages.success(request, "Password reset successfully! You can now log in.")
        return redirect("login")
    
    return render(request, "myapp/reset_password.html")

from django.shortcuts import render, redirect

