from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from accounts.models import User
from warehouse.models import Product, Warehouse, StockMovement
from warehouse.services import apply_movement
from debtors.models import Debt, DebtHistory
from .models import Order, OrderItem


class OrderItemCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3)

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Miqdor noldan katta bo'lishi kerak.")
        return value


class OrderCreateSerializer(serializers.ModelSerializer):
    items = OrderItemCreateSerializer(many=True, write_only=True)
    customer_phone = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Order
        fields = ['id', 'warehouse', 'payment_type', 'customer_phone', 'items', 'total_amount', 'created_at']
        read_only_fields = ['id', 'total_amount', 'created_at']

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        customer_phone = validated_data.pop('customer_phone', None)
        cashier = self.context['request'].user
        warehouse = validated_data['warehouse']
        payment_type = validated_data['payment_type']

        customer = None
        if customer_phone:
            try:
                customer = User.objects.get(phone_number=customer_phone, role='USER')
            except User.DoesNotExist:
                raise serializers.ValidationError({"customer_phone": "Bunday telefon raqamli mijoz topilmadi."})

        # Agar to'lov nasiya bo'lsa, mijoz majburiy va qarz limitini tekshiramiz
        if payment_type == Order.PaymentType.DEBT:
            if not customer:
                raise serializers.ValidationError({"customer_phone": "Nasiya savdo qilish uchun mijoz ko'rsatilishi shart."})
            
            # Mijozning qarz profilini olamiz (agar bo'lmasa yaratamiz)
            debt_profile, _ = Debt.objects.get_or_create(user=customer)
            if debt_profile.is_blocked:
                raise serializers.ValidationError({"non_field_errors": "Bu mijoz menejer tomonidan bloklangan!"})

        # Chekni yaratamiz (boshlang'ich summa 0 bilan)
        order = Order.objects.create(
            cashier=cashier,
            customer=customer,
            warehouse=warehouse,
            payment_type=payment_type,
            total_amount=Decimal("0.00")
        )

        total_order_amount = Decimal("0.00")

        for item_data in items_data:
            product_id = item_data['product_id']
            quantity = item_data['quantity']

            try:
                product = Product.objects.get(pk=product_id, is_active=True)
            except Product.DoesNotExist:
                raise serializers.ValidationError({"items": f"ID={product_id} bo'lgan faol mahsulot topilmadi."})

            price = product.sell_price
            item_total = price * quantity
            total_order_amount += item_total

            # 1. Chek elementini yaratish
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=price,
                total_price=item_total
            )

            # 2. Omdeordan mahsulotni chiqarish (apply_movement orqali FEFO bo'yicha)
            try:
                apply_movement(
                    user=cashier,
                    product=product,
                    movement_type=StockMovement.Type.OUT,
                    quantity=quantity,
                    from_warehouse=warehouse,
                    note=f"Chek #{order.id} orqali sotuv"
                )
            except Exception as e:
                raise serializers.ValidationError({"items": str(e)})

        # Chekning umumiy summasini yozib saqlaymiz
        order.total_amount = total_order_amount
        order.save()

        # 3. Agar nasiya bo'lsa, qarz balansini yangilaymiz va tarixga yozamiz
        if payment_type == Order.PaymentType.DEBT:
            debt_profile, _ = Debt.objects.get_or_create(user=customer)
            
            # Limitdan oshib ketganini tekshiramiz
            if (debt_profile.total_debt + total_order_amount) > debt_profile.max_limit:
                raise serializers.ValidationError({
                    "non_field_errors": f"Mijozning qarz limiti yetmaydi! Max limit: {debt_profile.max_limit}, Hozirgi qarz: {debt_profile.total_debt}, Yangi xarid: {total_order_amount}"
                })

            debt_profile.total_debt += total_order_amount
            debt_profile.save()

            DebtHistory.objects.create(
                user=customer,
                order=order,
                amount=total_order_amount,
                transaction_type='TAKEN',
                cashier=cashier,
                comment=f"Chek #{order.id} bo'yicha nasiya savdo"
            )

        return order


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    barcode = serializers.CharField(source='product.barcode', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'barcode', 'quantity', 'price', 'total_price']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    cashier_phone = serializers.CharField(source='cashier.phone_number', read_only=True)
    customer_phone = serializers.CharField(source='customer.phone_number', read_only=True, default=None)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'cashier', 'cashier_phone', 'customer', 'customer_phone',
            'warehouse', 'warehouse_name', 'payment_type', 'total_amount',
            'created_at', 'items'
        ]
        read_only_fields = fields