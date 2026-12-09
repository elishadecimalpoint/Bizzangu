from rest_framework import parsers, serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.core.viewsets import AuditedModelViewSet
from apps.enquiries.views import IsBizzanguStaff

from .models import BlogPost, Testimonial

CONTENT_EDITORS = {Role.MARKETING, Role.STORE_MANAGER}


class BlogPostSerializer(serializers.ModelSerializer):
    cover_url = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = BlogPost
        fields = ["id", "title", "slug", "excerpt", "body", "cover_image", "cover_url", "status", "published_at",
                  "author_name", "created_at", "updated_at"]
        read_only_fields = ["published_at"]
        extra_kwargs = {"cover_image": {"write_only": True, "required": False}, "slug": {"required": False}}

    def get_cover_url(self, o):
        return o.cover_image.url if o.cover_image else None

    def get_author_name(self, o):
        return (o.author.get_full_name() or o.author.username) if o.author else "Bizzangu"


class TestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = ["id", "quote", "name", "role", "is_published", "sort_order"]


class BlogPostViewSet(AuditedModelViewSet):
    queryset = BlogPost.objects.select_related("author")
    serializer_class = BlogPostSerializer
    permission_classes = [IsBizzanguStaff]
    write_roles = CONTENT_EDITORS
    parser_classes = [parsers.JSONParser, parsers.MultiPartParser, parsers.FormParser]
    filterset_fields = ["status"]
    search_fields = ["title", "body"]

    def perform_create(self, serializer):
        obj = serializer.save(author=self.request.user)
        from apps.core import audit

        audit.record("blogpost.create", obj)


class TestimonialViewSet(AuditedModelViewSet):
    queryset = Testimonial.objects.all()
    serializer_class = TestimonialSerializer
    permission_classes = [IsBizzanguStaff]
    write_roles = CONTENT_EDITORS


class PublicBlogView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, slug=None):
        qs = BlogPost.objects.filter(status=BlogPost.Status.PUBLISHED).select_related("author")
        if slug:
            post = qs.filter(slug=slug).first()
            return Response(BlogPostSerializer(post).data) if post else Response({"detail": "Not found"}, status=404)
        return Response([{k: v for k, v in BlogPostSerializer(p).data.items() if k != "body"} for p in qs[:50]])


class PublicTestimonialsView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(TestimonialSerializer(Testimonial.objects.filter(is_published=True)[:12], many=True).data)
