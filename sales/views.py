from rest_framework import viewsets, mixins, permissions
from accounts.permissions import IsManagerOrCashier
from .models import Order
from .serializers import OrderCreateSerializer, OrderSerializer


class OrderViewSet(mixins.CreateModelMixin,
                   mixins.RetrieveModelMixin,
                   mixins.ListModelMixin,
                   viewsets.GenericViewSet):
    """
    Kassir va Menejerlar uchun savdo (Order) amaliyotlari:
    - POST: Yangi chek yaratish va savdo qilish (Kassir)
    - GET: Cheklar tarixini ko'rish (Menejer barchasini, Kassir o'zi qilganlarini)
    """
    permission_classes = [IsManagerOrCashier]

    def get_queryset(self):
        qs = Order.objects.select_related(
            "cashier", "customer", "warehouse"
        ).prefetch_related("items__product").order_by("-created_at")
        
        user = self.request.user
        # Agar foydalanuvchi manager bo'lmasa (ya'ni kassir bo'lsa), faqat o'zi qilgan savdolarni ko'radi
        if user.role != "manager":
            qs = qs.filter(cashier=user)
            
        # Filtrlash imkoniyatlari (ixtiyoriy): ?warehouse=1  yoki  ?payment_type=debt
        warehouse_id = self.request.query_params.get("warehouse")
        payment_type = self.request.query_params.get("payment_type")
        
        if warehouse_id:
            qs = qs.filter(warehouse_id=warehouse_id)
        if payment_type:
            qs = qs.filter(payment_type=payment_type)
            
        return qs

    def get_serializer_class(self):
        if self.action == "create":
            return OrderCreateSerializer
        return OrderSerializer
