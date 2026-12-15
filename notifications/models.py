from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

class NotificationLog(models.Model):
    NOTIFICATION_TYPES = (
        ('EXPIRED', 'Muddati o\'tgan mahsulot'),
        ('LOW_STOCK', 'Kam qolgan mahsulot'),
        ('DEBT_OVERDUE', 'Muddati o\'tgan qarz'),
        ('SMS_SENT', 'Yuborilgan SMS hisoboti'),
    )
    
    LEVEL_CHOICES = (
        ('INFO', 'Sariq (Ogohlantirish)'),
        ('CRITICAL', 'Qizil (Xavfli)'),
    )

    title = models.CharField(max_length=255, verbose_name="Sarlavha")
    message = models.TextField(verbose_name="Xabar matni")
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='INFO')
    
    # Ixtiyoriy: Qaysi ob'ektga tegishli ekanligini bog'lash uchun (masalan, Product yoki Debt)
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')

    is_read = models.BooleanField(default=False, verbose_name="Menejer o'qidimi")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqti")

    class Meta:
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Bildirishnomalar"
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_notification_type_display()}] - {self.title}"

