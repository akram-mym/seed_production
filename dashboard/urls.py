
# dashboard/urls.py

from django.urls import include, path
from account import views


urlpatterns = [
    path('account/ping-session/', views.ping_session, name='account_ping_session'),
    path('', include(('account.urls', 'account'), namespace='account')),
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
    path('permissions/', include(('permissions.urls', 'permissions'), namespace='permissions')),
    path('bills/', include('bills.urls', namespace='bills')),
]