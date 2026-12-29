"""What the public sees of a clinic."""
from rest_framework import serializers

from apps.directory.contact import channels
from apps.directory.serializers import FAQSerializer, SEOMixin, TreatmentPriceSerializer

from .serializers import (
    ClinicDetailSerializer, ClinicGallerySerializer, ClinicListSerializer,
    ClinicServiceSerializer,
)


class PublicClinicListSerializer(ClinicListSerializer):
    distance_km = serializers.SerializerMethodField()
    lowest_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True, default=None)
    has_whatsapp = serializers.SerializerMethodField()
    treatments = serializers.SerializerMethodField()

    class Meta(ClinicListSerializer.Meta):
        fields = ClinicListSerializer.Meta.fields + [
            'name_ne', 'area', 'municipality', 'province', 'latitude', 'longitude', 'website', 'has_whatsapp',
            'accepts_online_requests', 'last_verified_at', 'is_featured', 'distance_km', 'lowest_price', 'treatments',
        ]

    def get_distance_km(self, obj):
        distance = getattr(obj, 'distance_km', None)
        return None if distance is None else round(distance, 1)

    def get_has_whatsapp(self, obj):
        return bool(obj.whatsapp)

    def get_treatments(self, obj):
        # Filled by the prefetch in the view.
        return [{'name': s.treatment.name, 'slug': s.treatment.slug} for s in getattr(obj, 'confirmed_services', [])[:4]]


class PublicClinicDetailSerializer(SEOMixin, ClinicDetailSerializer):
    services = serializers.SerializerMethodField()
    gallery = serializers.SerializerMethodField()
    prices = serializers.SerializerMethodField()
    dentists = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()
    faqs = serializers.SerializerMethodField()
    contact_channels = serializers.SerializerMethodField()
    sources = serializers.SerializerMethodField()
    is_claimed = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()

    class Meta(ClinicDetailSerializer.Meta):
        fields = [f for f in ClinicDetailSerializer.Meta.fields if f not in ('owner_name',)] + [
            'name_ne', 'province', 'municipality', 'ward', 'area', 'postal_code', 'phone_alt', 'whatsapp',
            'facebook_url', 'instagram_url', 'google_maps_url', 'booking_url', 'accepts_online_requests',
            'last_verified_at', 'is_featured', 'seo',
            'prices', 'dentists', 'reviews', 'faqs', 'contact_channels', 'sources', 'is_claimed', 'location',
        ]

    def get_services(self, obj):
        services = obj.services.filter(is_active=True, is_approved=True, is_confirmed=True).select_related('treatment')
        return ClinicServiceSerializer(services, many=True).data

    def get_gallery(self, obj):
        images = obj.gallery.filter(is_approved=True, purpose='photo')
        return ClinicGallerySerializer(images, many=True, context=self.context).data

    def get_prices(self, obj):
        prices = obj.treatment_prices.filter(is_published=True, treatment__is_published=True)
        return TreatmentPriceSerializer(prices.select_related('treatment', 'clinic'), many=True).data

    def get_dentists(self, obj):
        from apps.dentists.serializers import DentistListSerializer
        dentists = obj.dentists.public().select_related('clinic')
        return DentistListSerializer(dentists, many=True, context=self.context).data

    def get_reviews(self, obj):
        reviews = obj.reviews.filter(is_approved=True, deleted_at__isnull=True).select_related('patient')[:20]
        return [{
            # First name only: visiting a clinic is health information.
            'id': str(r.pk), 'name': r.patient.first_name or 'Patient', 'rating': r.rating, 'title': r.title,
            'body': r.body, 'is_verified_visit': r.is_verified_visit, 'created_at': r.created_at,
            'reply': r.reply.body if hasattr(r, 'reply') else None,
        } for r in reviews]

    def get_faqs(self, obj):
        return FAQSerializer(obj.faqs.filter(is_published=True), many=True).data

    def get_contact_channels(self, obj):
        return channels(obj)

    def get_sources(self, obj):
        return [
            {'type': s.source_type, 'label': s.get_source_type_display(), 'url': s.url, 'licence': s.licence,
             'collected_at': s.collected_at}
            for s in obj.data_sources.all()
        ]

    def get_is_claimed(self, obj):
        return obj.owner_id is not None

    def get_location(self, obj):
        loc = obj.location
        trail = []
        while loc:
            trail.insert(0, {'name': loc.name, 'slug': loc.slug, 'kind': loc.kind})
            loc = loc.parent
        return trail
