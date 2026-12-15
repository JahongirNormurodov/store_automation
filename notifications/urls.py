from django.urls import path
from .views import NotificationListView, NotificationMarkReadView

urlpatterns = [
    path('alerts/', NotificationListView.as_view(), name='notification-list'),
    path('alerts/<int:pk>/read/', NotificationMarkReadView.as_view(), name='notification-mark-read'),
]