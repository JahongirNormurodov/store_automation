from rest_framework import serializers
from .models import Debt, DebtHistory

class DebtSerializer(serializers.ModelSerializer):
    # Mijozning ma'lumotlarini chiroyli JSON qilib qo'shib beradi
    user_details = serializers.SerializerMethodField()

    class Meta:
        model = Debt
        fields = ['id', 'user', 'user_details', 'total_debt', 'max_limit', 'is_blocked', 'last_payment_date', 'updated_at']
        read_only_fields = ['id', 'user', 'total_debt', 'last_payment_date']

    def get_user_details(self, obj):
        return {
            "id": obj.user.id,
            "first_name": getattr(obj.user, 'first_name', ''),
            "last_name": getattr(obj.user, 'last_name', ''),
            "phone_number": obj.user.phone_number  # phone_number ga to'g'irlandi
        }


class DebtHistorySerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    cashier_phone = serializers.CharField(source='cashier.phone_number', read_only=True)

    class Meta:
        model = DebtHistory
        fields = [
            'id', 'user', 'order', 'amount', 'transaction_type', 
            'transaction_type_display', 'cashier', 'cashier_phone', 
            'comment', 'created_at'
        ]
        read_only_fields = ['id', 'cashier', 'created_at']
