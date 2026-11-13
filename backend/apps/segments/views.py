from rest_framework import status, filters
from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from apps.core.permissions import IsStaffActor, IsCampaignManager
from apps.segments.models import AudienceSegment
from apps.segments.serializers import AudienceSegmentSerializer, SegmentPreviewSerializer
from apps.segments.evaluator import validate_and_build_q_object
from apps.audience.models import AudienceRecord
from apps.audience.serializers import AudienceRecordSerializer

class SegmentBaseView:
    permission_classes = [IsStaffActor, IsCampaignManager]

    def get_queryset(self):
        org = self.request.active_organization
        if not org:
            return AudienceSegment.objects.none()
        return AudienceSegment.objects.select_related('created_by').filter(organization=org)

class SegmentListCreateView(SegmentBaseView, ListCreateAPIView):
    serializer_class = AudienceSegmentSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['-created_at']

class SegmentDetailUpdateView(SegmentBaseView, RetrieveUpdateDestroyAPIView):
    serializer_class = AudienceSegmentSerializer
    lookup_field = 'id'

class SegmentPreviewView(APIView):
    permission_classes = [IsStaffActor, IsCampaignManager]

    def post(self, request):
        serializer = SegmentPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        criteria = serializer.validated_data['criteria']
        org = request.active_organization
        if not org:
            return Response({'detail': 'Active organization required.'}, status=status.HTTP_400_BAD_REQUEST)

        q_object = validate_and_build_q_object(criteria)
        qs = AudienceRecord.objects.filter(organization=org).filter(q_object)

        matching_count = qs.count()
        sample_records = AudienceRecordSerializer(qs[:5], many=True).data

        return Response({
            'matching_count': matching_count,
            'sample_records': sample_records,
        }, status=status.HTTP_200_OK)

