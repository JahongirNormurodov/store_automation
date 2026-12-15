from rest_framework import serializers
from .models import NotificationLog

class NotificationLogSerializer(serializers.ModelSerializer):
    # Enum tanlovlarining chiroyli matnli ko'rinishini frontga uzatamiz
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    level_display = serializers.CharField(source='get_level_display', read_only=True)  # get_level_choices_display -> get_level_display ga o'zgartirildi

    class Meta:
        model = NotificationLog
        fields = [
            'id', 
            'title', 
            'message', 
            'notification_type', 
            'notification_type_display', 
            'level', 
            'level_display', 
            'is_read', 
            'created_at'
        ]
        read_only_fields = ['id', 'title', 'message', 'notification_type', 'level', 'created_at']
