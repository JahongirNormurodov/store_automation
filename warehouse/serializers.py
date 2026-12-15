from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers
from .models import Product, Warehouse, StockMovement, Batch, Category, Stock
from .services import apply_movement


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class WarehouseSerializer(serializers.ModelSerializer): 
    class Meta:
        model = Warehouse
        fields = ["id", "name", "address"]


class ProductSerializer(serializers.ModelSerializer):
    total_quantity = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "barcode", "category", "cost_price", "sell_price",
                  "is_active", "min_quantity", "has_expiry", "total_quantity"]
        extra_kwargs = {
            "barcode": {"error_messages": {"unique": "This barcode already exists."}},
        }

    def get_total_quantity(self, obj):
        return obj.stocks.aggregate(t=Sum("quantity"))["t"] or Decimal("0")
    
    def validate_cost_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value
    
    def validate_sell_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0.")
        return value


class ProductCashierSerializer(serializers.ModelSerializer):
    """Kassir uchun: cost_price ko'rinmaydi, faqat sell_price va qoldiq."""
    total_quantity = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "barcode", "category", "sell_price", "total_quantity"]
        read_only_fields = fields

    def get_total_quantity(self, obj):
        return obj.stocks.aggregate(t=Sum("quantity"))["t"] or Decimal("0")


# StockSerializer endi to'g'ri joyda (tashqarida)
class StockSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    barcode = serializers.CharField(source="product.barcode", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = Stock
        fields = ["id", "product", "product_name", "barcode",
                  "warehouse", "warehouse_name", "quantity", "shelf"]
        read_only_fields = fields


class BatchSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    days_left = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = Batch
        fields = ["id", "product", "product_name", "warehouse", "warehouse_name",
                  "quantity", "expiry_date", "days_left", "status"]
        read_only_fields = fields

    def get_days_left(self, obj):
        if not obj.expiry_date:
            return None
        return (obj.expiry_date - timezone.localdate()).days

    def get_status(self, obj):
        days = self.get_days_left(obj)
        if days is None:
            return "no_expiry"
        if days < 0:
            return "expired"
        if days <= 7:
            return "expiring_soon"
        return "ok"


class StockMovementCreateSerializer(serializers.ModelSerializer):
    expiry_date = serializers.DateField(required=False, write_only=True)

    class Meta:
        model = StockMovement
        fields = ["id", "product", "movement_type", "quantity",
                  "from_warehouse", "to_warehouse", "expiry_date", "note"]

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Miqdor noldan katta bo'lishi kerak.")
        return value

    def validate(self, attrs):
        t = attrs["movement_type"]
        src = attrs.get("from_warehouse")
        dst = attrs.get("to_warehouse")
        T = StockMovement.Type

        if t == T.IN:
            if not dst or src:
                raise serializers.ValidationError("Kirimda faqat to_warehouse ko'rsatiladi.")
            if attrs["product"].has_expiry and not attrs.get("expiry_date"):
                raise serializers.ValidationError({"expiry_date": "Bu mahsulot uchun muddat majburiy."})

        elif t in (T.OUT, T.WASTE):
            if not src or dst:
                raise serializers.ValidationError("Chiqimda faqat from_warehouse ko'rsatiladi.")
            if t == T.WASTE and not attrs.get("note"):
                raise serializers.ValidationError({"note": "Spisaniya sababi majburiy."})

        elif t == T.TRANSFER:
            if not src or not dst:
                raise serializers.ValidationError("O'tkazmada ikkala ombor ham kerak.")
            if src == dst:
                raise serializers.ValidationError("Omborlar bir xil bo'lmasligi kerak.")

        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        return apply_movement(user=user, **validated_data)


class StockMovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    type_display = serializers.CharField(source="get_movement_type_display", read_only=True)
    created_by_phone = serializers.CharField(source="created_by.phone_number", read_only=True)
    from_warehouse_name = serializers.CharField(source="from_warehouse.name", read_only=True, default=None)
    to_warehouse_name = serializers.CharField(source="to_warehouse.name", read_only=True, default=None)

    class Meta:
        model = StockMovement
        fields = ["id", "product", "product_name", "movement_type", "type_display",
                  "quantity", "from_warehouse_name", "to_warehouse_name",
                  "created_by_phone", "note", "created_at"]
        read_only_fields = fields


class LowStockSerializer(serializers.Serializer):
    total = serializers.DecimalField(max_digits=12, decimal_places=3,read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "barcode", "total", "min_quantity"]
