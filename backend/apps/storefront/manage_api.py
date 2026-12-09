"""Dashboard endpoints for running the store: discounts, shipping, tax, reviews, images."""
from rest_framework import parsers, serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import Role
from apps.core.viewsets import TenantPrimaryKeyRelatedField, TenantScopedViewSet
from apps.products.models import Product, ProductImage

from .models import DiscountCode, Review, ShippingZone, TaxRate

STORE_MANAGERS = {Role.STORE_MANAGER, Role.MARKETING}


class DiscountSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiscountCode
        fields = ["id", "client", "code", "description", "kind", "value", "min_subtotal", "starts_at", "ends_at",
                  "max_uses", "uses", "once_per_customer", "is_active", "created_at"]
        read_only_fields = ["uses"]
        extra_kwargs = {"client": {"required": False}}

    def validate(self, attrs):
        kind, value = attrs.get("kind", getattr(self.instance, "kind", "")), attrs.get("value", getattr(self.instance, "value", 0))
        if kind == "percent" and not (0 < value <= 100):
            raise serializers.ValidationError({"value": "Percentage must be between 1 and 100."})
        if kind == "fixed" and value <= 0:
            raise serializers.ValidationError({"value": "Enter an amount above zero."})
        return attrs


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShippingZone
        fields = ["id", "client", "name", "countries", "rate", "free_over", "delivery_estimate", "sort_order", "is_active"]
        extra_kwargs = {"client": {"required": False}}

    def validate_countries(self, v):
        if not isinstance(v, list) or not v:
            raise serializers.ValidationError('Enter a list of country codes, e.g. ["US","CA"] or ["*"].')
        return [str(c).strip().upper() for c in v]


class TaxSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxRate
        fields = ["id", "client", "country", "name", "rate", "applies_to_shipping", "registration_number", "is_active"]
        extra_kwargs = {"client": {"required": False}}

    def validate_country(self, v):
        return v.strip().upper()[:2]


class ReviewModerationSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    author = serializers.CharField(source="shopper.name", read_only=True)
    author_email = serializers.CharField(source="shopper.email", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "product", "product_name", "product_sku", "author", "author_email", "order", "rating", "title",
                  "body", "status", "reply", "created_at"]
        read_only_fields = ["product", "order", "rating", "title", "body", "created_at"]


class ProductImageSerializer(serializers.ModelSerializer):
    product = TenantPrimaryKeyRelatedField(queryset=Product.objects.all())
    url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["id", "product", "image", "url", "alt", "sort_order"]
        extra_kwargs = {"image": {"write_only": True}}

    def get_url(self, obj):
        return obj.image.url if obj.image else None

    def validate_image(self, img):
        if img.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Images must be 5 MB or smaller.")
        if (getattr(img, "content_type", "") or "").lower() not in ("image/jpeg", "image/png", "image/webp"):
            raise serializers.ValidationError("Upload a JPG, PNG or WebP image.")
        return img


class DiscountViewSet(TenantScopedViewSet):
    queryset = DiscountCode.objects.all()
    serializer_class = DiscountSerializer
    write_roles = STORE_MANAGERS
    filterset_fields = ["is_active", "kind"]
    search_fields = ["code", "description"]


class ShippingZoneViewSet(TenantScopedViewSet):
    queryset = ShippingZone.objects.all()
    serializer_class = ZoneSerializer
    write_roles = STORE_MANAGERS


class TaxRateViewSet(TenantScopedViewSet):
    queryset = TaxRate.objects.all()
    serializer_class = TaxSerializer
    write_roles = {Role.STORE_MANAGER}


class ReviewModerationViewSet(TenantScopedViewSet):
    queryset = Review.objects.select_related("product", "shopper")
    serializer_class = ReviewModerationSerializer
    tenant_field = "product__client"
    write_roles = STORE_MANAGERS | {Role.SUPPORT_AGENT}
    filterset_fields = ["status", "rating", "product"]
    search_fields = ["title", "body", "shopper__email", "product__name"]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def resolve_client(self, data, instance):
        return instance.product.client if instance else None


class ProductImageViewSet(TenantScopedViewSet):
    queryset = ProductImage.objects.select_related("product")
    serializer_class = ProductImageSerializer
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    write_roles = {Role.STORE_MANAGER, Role.PRODUCT_RESEARCHER, Role.CLIENT_OWNER}
    filterset_fields = ["product"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def resolve_client(self, data, instance):
        product = data.get("product") or (instance.product if instance else None)
        return product.client if product else None

    def perform_create(self, serializer):
        self._check_tenant(serializer)
        product = serializer.validated_data["product"]
        serializer.save(client=product.client, sort_order=product.images.count())

    def perform_destroy(self, instance):
        instance.image.delete(save=False)
        instance.delete()
