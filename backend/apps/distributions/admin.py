from django.contrib import admin
from apps.distributions.models import DistributionJob, DeliveryRecord, DeliveryAttempt


@admin.register(DistributionJob)
class DistributionJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'campaign', 'status', 'scheduled_at', 'total_targets', 'delivered_count', 'failed_count')
    list_filter = ('status',)


@admin.register(DeliveryRecord)
class DeliveryRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'distribution_job', 'channel', 'delivered_language', 'status', 'attempt_count')
    list_filter = ('status', 'delivered_language')


@admin.register(DeliveryAttempt)
class DeliveryAttemptAdmin(admin.ModelAdmin):
    list_display = ('delivery_record', 'attempt_number', 'status', 'error_classification', 'retry_eligible')
    list_filter = ('status', 'error_classification', 'retry_eligible')
