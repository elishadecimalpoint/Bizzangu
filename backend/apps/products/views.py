from rest_framework import serializers

from apps.core.permissions import CATALOGUE_WRITERS, SUPPLIER_WRITERS
from apps.core.viewsets import TenantPrimaryKeyRelatedField, TenantScopedViewSet
from apps.suppliers.models import Supplier

from .models import Category, Listing, Product, SupplierOffer


def _same_client(attrs, instance, *fields):
    """Ensure related objects belong to the same client as the record."""
    client = attrs.get("client") or getattr(instance, "client", None)
    for f in fields:
        related = attrs.get(f)
        if related is not None and client is not None and related.client_id != client.pk:
            raise serializers.ValidationError({f: "Must belong to the same client."})


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "client", "name", "slug", "parent"]
        extra_kwargs = {"client": {"required": False}}


class SupplierOfferSerializer(serializers.ModelSerializer):
    product = TenantPrimaryKeyRelatedField(queryset=Product.objects.all())
    supplier = TenantPrimaryKeyRelatedField(queryset=Supplier.objects.all())
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    landed_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = SupplierOffer
        fields = ["id", "product", "supplier", "supplier_name", "supplier_product_ref", "supplier_product_url",
                  "purchase_cost", "shipping_cost", "landed_cost", "currency", "minimum_order_qty",
                  "dispatch_days", "shipping_method", "stock_available", "is_primary", "last_checked_at"]

    def validate(self, attrs):
        product = attrs.get("product") or self.instance.product
        supplier = attrs.get("supplier") or self.instance.supplier
        if product.client_id != supplier.client_id:
            raise serializers.ValidationError("Product and supplier must belong to the same client.")
        return attrs


class ListingSerializer(serializers.ModelSerializer):
    product = TenantPrimaryKeyRelatedField(queryset=Product.objects.all())

    class Meta:
        model = Listing
        fields = ["id", "product", "channel", "connection", "external_id", "title", "price", "currency",
                  "quantity", "track_stock", "status", "last_synced_at", "sync_error"]
        read_only_fields = ["last_synced_at", "sync_error"]

    def validate(self, attrs):
        product = attrs.get("product") or self.instance.product
        conn = attrs.get("connection")
        if conn is not None and conn.client_id != product.client_id:
            raise serializers.ValidationError({"connection": "Connection belongs to a different client."})
        return attrs


class ProductSerializer(serializers.ModelSerializer):
    category = TenantPrimaryKeyRelatedField(queryset=Category.objects.all(), required=False, allow_null=True)
    supplier_offers = SupplierOfferSerializer(many=True, read_only=True)
    listings = ListingSerializer(many=True, read_only=True)
    landed_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True, allow_null=True)
    gross_contribution = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True, allow_null=True)

    class Meta:
        model = Product
        fields = ["id", "client", "sku", "name", "category", "description", "specifications", "image_urls",
                  "selling_price", "currency", "delivery_estimate", "status", "is_demo",
                  "landed_cost", "gross_contribution", "supplier_offers", "listings",
                  "created_at", "updated_at"]
        extra_kwargs = {"client": {"required": False}}

    def validate(self, attrs):
        _same_client(attrs, self.instance, "category")
        return attrs


class CategoryViewSet(TenantScopedViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    write_roles = CATALOGUE_WRITERS
    search_fields = ["name"]


class ProductViewSet(TenantScopedViewSet):
    queryset = Product.objects.select_related("category").prefetch_related(
        "supplier_offers__supplier", "listings")
    serializer_class = ProductSerializer
    write_roles = CATALOGUE_WRITERS
    filterset_fields = ["status", "category", "is_demo"]
    search_fields = ["sku", "name", "description"]
    ordering_fields = ["sku", "name", "selling_price", "created_at"]


class SupplierOfferViewSet(TenantScopedViewSet):
    queryset = SupplierOffer.objects.select_related("product", "supplier")
    serializer_class = SupplierOfferSerializer
    write_roles = SUPPLIER_WRITERS | CATALOGUE_WRITERS
    filterset_fields = ["product", "supplier", "is_primary"]

    def resolve_client(self, data, instance):
        product = data.get("product") or (instance.product if instance else None)
        return product.client if product else None

    def perform_create(self, serializer):
        self._check_tenant(serializer)
        obj = serializer.save(client=serializer.validated_data["product"].client)
        from apps.core import audit

        audit.record("supplieroffer.create", obj)


class ListingViewSet(TenantScopedViewSet):
    queryset = Listing.objects.select_related("product", "connection")
    serializer_class = ListingSerializer
    write_roles = CATALOGUE_WRITERS
    filterset_fields = ["product", "channel", "status", "connection"]
    search_fields = ["external_id", "title", "product__sku"]

    def resolve_client(self, data, instance):
        product = data.get("product") or (instance.product if instance else None)
        return product.client if product else None

    def perform_create(self, serializer):
        self._check_tenant(serializer)
        obj = serializer.save(client=serializer.validated_data["product"].client)
        from apps.core import audit

        audit.record("listing.create", obj)
