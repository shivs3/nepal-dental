from rest_framework import serializers


class AppointmentSummarySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    clinic_name = serializers.CharField(allow_null=True)
    dentist_name = serializers.CharField(allow_null=True)
    scheduled_at = serializers.DateTimeField(allow_null=True)
    status = serializers.CharField()
    service_name = serializers.CharField(allow_null=True)


class PatientDashboardSerializer(serializers.Serializer):
    upcoming_appointments = AppointmentSummarySerializer(many=True)
    recent_appointments = AppointmentSummarySerializer(many=True)
    saved_clinics = serializers.ListField()
    total_appointments = serializers.IntegerField()
    pending_reviews = serializers.IntegerField()
    medical_history_count = serializers.IntegerField()


class RevenueChartSerializer(serializers.Serializer):
    date = serializers.DateField()
    revenue = serializers.DecimalField(max_digits=12, decimal_places=2)


class AppointmentStatSerializer(serializers.Serializer):
    status = serializers.CharField()
    count = serializers.IntegerField()


class ClinicDashboardSerializer(serializers.Serializer):
    today_appointments = serializers.IntegerField()
    pending_appointments = serializers.IntegerField()
    this_month_revenue = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)
    total_patients = serializers.IntegerField()
    average_rating = serializers.FloatField(allow_null=True)
    pending_reviews = serializers.IntegerField()
    recent_appointments = AppointmentSummarySerializer(many=True)
    revenue_chart_data = RevenueChartSerializer(many=True)
    appointment_stats_by_status = AppointmentStatSerializer(many=True)


class MonthlyGrowthSerializer(serializers.Serializer):
    month = serializers.CharField()
    users = serializers.IntegerField()
    appointments = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)


class TopClinicSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    city = serializers.CharField(allow_null=True)
    total_revenue = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)
    total_appointments = serializers.IntegerField()
    average_rating = serializers.FloatField(allow_null=True)


class AdminDashboardSerializer(serializers.Serializer):
    total_users = serializers.IntegerField()
    total_clinics = serializers.IntegerField()
    total_appointments = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)
    pending_verifications = serializers.IntegerField()
    today_registrations = serializers.IntegerField()
    monthly_growth_data = MonthlyGrowthSerializer(many=True)
    top_clinics = TopClinicSerializer(many=True)
    recent_activities = serializers.ListField()
