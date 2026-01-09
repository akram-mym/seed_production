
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
    path('sbc/', include(('seedbuyer.urls', 'sbc'), namespace='seedbuyer')),
    path('bank/', include(('bank.urls', 'bank'), namespace='bank')),
    path('product/', include(('product.urls', 'product'), namespace='product')),
    path('sd/', include(('seeddealer.urls', 'seeddealer'), namespace='seeddealer')),
]

