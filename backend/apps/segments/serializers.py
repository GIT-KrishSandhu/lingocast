from rest_framework import serializers
from apps.segments.models import AudienceSegment
from apps.segments.evaluator import validate_and_build_q_object
from apps.audience.models import AudienceRecord
from apps.audience.serializers import AudienceRecordSerializer

class AudienceSegmentSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    matching_count = serializers.SerializerMethodField()

    class Meta:
        model = AudienceSegment
        fields = [
            'id',
            'name',
            'description',
            'criteria',
            'created_by',
            'created_by_name',
            'matching_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at', 'matching_count']

    def get_matching_count(self, obj):
        try:
            q = validate_and_build_q_object(obj.criteria)
            return AudienceRecord.objects.filter(organization=obj.organization).filter(q).count()
        except Exception:
            return 0

    def validate_name(self, value):
        request = self.context.get('request')
        org = getattr(request, 'active_organization', None)
        if org:
            qs = AudienceSegment.objects.filter(organization=org, name__iexact=value.strip())
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError('A segment with this name already exists in your organization.')
        return value.strip()

    def validate_criteria(self, value):
        # Ensure criteria validates against evaluator
        validate_and_build_q_object(value)
        return value

    def create(self, validated_data):
        request = self.context['request']
        validated_data['organization'] = request.active_organization
        validated_data['created_by'] = request.user
        return super().create(validated_data)

class SegmentPreviewSerializer(serializers.Serializer):
    criteria = serializers.JSONField(required=True)

    def validate_criteria(self, value):
        validate_and_build_q_object(value)
        return value

