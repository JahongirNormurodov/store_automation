from django.urls import path
from .views import (
    ManagerDebtListView, 
    ManagerUpdateLimitView,
    CashierPayDebtView, 
    ClientDebtProfileView
)

urlpatterns = [
    path('manager/list/', ManagerDebtListView.as_view(), name='manager-debt-list'),
    path('manager/update/<int:user_id>/', ManagerUpdateLimitView.as_view(), name='manager-update-limit'),
    path('cashier/pay/', CashierPayDebtView.as_view(), name='cashier-pay-debt'),
    path('client/my-debt/', ClientDebtProfileView.as_view(), name='client-debt-profile'),
]