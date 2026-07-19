
# dashboard/urls.py
from django.urls import path, include
from dashboard import views


urlpatterns = [
    path('', include('myapp.urls')),  # Main app URLs
    # Account URLs with explicit namespace
    path('account/', include(('account.urls', 'account'), namespace='account')),
    path('csg/', include(('seed_growers.urls', 'seed_growers'), namespace='seed_growers')),
    path('land/', include(('land.urls', 'land'), namespace='land')),
    path('common/', include(('common.urls', 'common'), namespace='common')),
    path('sbc/', include(('seedbuyer.urls', 'seedbuyer'), namespace='seedbuyer')),
    path('bank/', include(('bank.urls', 'bank'), namespace='bank')),
    path('product/', include(('product.urls', 'product'), namespace='product')),
    path('sd/', include(('seeddealer.urls', 'seeddealer'), namespace='seeddealer')),
    path('investment/', include(('investment.urls', 'investment'), namespace='investment')),
    path('invoice/', include(('invoice.urls', 'invoice'), namespace='invoice')),
    path('shareholder/', include(('shareholder.urls', 'shareholder'), namespace='shareholder')),    
    path('worker/', include(('worker.urls', 'worker'), namespace='worker')),
    #path('face_recognition/', include(('face_recognition.urls', 'face_recognition'), namespace='face_recognition')),
    
    
    
    

    
    
    
]

