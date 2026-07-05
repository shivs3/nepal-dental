from rest_framework import serializers


class SearchClinicSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    city = serializers.CharField()
    address = serializers.CharField()
    average_rating = serializers.FloatField(default=0)
    total_reviews = serializers.IntegerField(default=0)
    is_verified = serializers.BooleanField()
    is_emergency = serializers.BooleanField(default=False)
    specializations = serializers.ListField(child=serializers.CharField(), default=list)
    logo = serializers.SerializerMethodField()

    def get_logo(self, obj):
        request = self.context.get('request')
        if obj.get('logo') and request:
            return request.build_absolute_uri(obj['logo'])
        return obj.get('logo')


class SearchDentistSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    full_name = serializers.CharField()
    specialization = serializers.CharField()
    city = serializers.CharField()
    average_rating = serializers.FloatField(default=0)
    years_experience = serializers.IntegerField(default=0)
    is_verified = serializers.BooleanField()
    avatar = serializers.SerializerMethodField()

    def get_avatar(self, obj):
        request = self.context.get('request')
        if obj.get('avatar') and request:
            return request.build_absolute_uri(obj['avatar'])
        return obj.get('avatar')


class SearchServiceSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    category = serializers.CharField()
    price_min = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    price_max = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    clinic_name = serializers.CharField()
    clinic_id = serializers.UUIDField()


class NearbyClinicSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    city = serializers.CharField()
    address = serializers.CharField()
    latitude = serializers.FloatField(allow_null=True)
    longitude = serializers.FloatField(allow_null=True)
    distance_km = serializers.FloatField()
    average_rating = serializers.FloatField(default=0)
    is_emergency = serializers.BooleanField(default=False)
    is_verified = serializers.BooleanField()
    phone = serializers.CharField()


class AutocompleteSerializer(serializers.Serializer):
    type = serializers.CharField()
    label = serializers.CharField()
    value = serializers.CharField()
    id = serializers.CharField(allow_null=True, required=False)
