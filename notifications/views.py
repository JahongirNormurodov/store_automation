from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsManager  # Oldingi qadamda yaratgan permission klassimiz
from .models import NotificationLog
from .serializers import NotificationLogSerializer

class NotificationListView(APIView):
    """
    Menejer dashboard'i uchun barcha faol (o'qilmagan) bildirishnomalar ro'yxati.
    URL: GET /api/v1/notifications/alerts/
    """
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        # Faqat o'qilmagan (yangi) bildirishnomalarni eng birinchi kelgani bo'yicha saralaymiz
        notifications = NotificationLog.objects.filter(is_read=False).order_by('-created_at')
        
        # Agar so'rovda filtering bo'lsa (Masalan: faqat CRITICAL qizil xabarlarni ko'rish)
        level_filter = request.query_params.get('level')
        if level_filter:
            notifications = notifications.filter(level=level_filter)

        serializer = NotificationLogSerializer(notifications, many=True)
        return Response({
            "unread_count": notifications.count(),
            "notifications": serializer.data
        }, status=status.HTTP_200_OK)


class NotificationMarkReadView(APIView):
    """
    Menejer xabarnomani o'qiganda uni o'qilgan (is_read=True) deb belgilash.
    URL: PATCH /api/v1/notifications/alerts/<int:pk>/read/
    """
    permission_classes = [IsAuthenticated, IsManager]

    def patch(self, request, pk):
        try:
            notification = NotificationLog.objects.get(pk=pk)
        except NotificationLog.DoesNotExist:
            return Response({"error": "Bildirishnoma topilmadi"}, status=status.HTTP_404_NOT_FOUND)

        # Holatni o'zgartiramiz
        notification.is_read = True
        notification.save()
        
        return Response({
            "message": "Bildirishnoma o'qildi deb belgilandi.",
            "notification_id": notification.id
        }, status=status.HTTP_200_OK)
