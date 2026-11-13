import csv
import io
from rest_framework import status, filters
from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from apps.core.permissions import IsStaffActor, IsCampaignManager
from apps.audience.models import AudienceRecord
from apps.authentication.models import Recipient
from apps.audience.serializers import (
    AudienceRecordSerializer,
    AudienceRecordStatusSerializer,
)
from apps.audience.filters import AudienceRecordFilter

class AudienceBaseView:
    permission_classes = [IsStaffActor, IsCampaignManager]

    def get_queryset(self):
        org = self.request.active_organization
        if not org:
            return AudienceRecord.objects.none()
        return AudienceRecord.objects.select_related('recipient').filter(organization=org)

class AudienceListCreateView(AudienceBaseView, ListCreateAPIView):
    serializer_class = AudienceRecordSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = AudienceRecordFilter
    search_fields = ['full_name', 'email', 'phone', 'city', 'district', 'state']
    ordering_fields = ['full_name', 'email', 'created_at', 'age', 'city']
    ordering = ['-created_at']

class AudienceDetailUpdateView(AudienceBaseView, RetrieveUpdateDestroyAPIView):
    serializer_class = AudienceRecordSerializer
    lookup_field = 'id'

class AudienceStatusUpdateView(AudienceBaseView, APIView):
    def patch(self, request, id):
        audience_record = self.get_queryset().filter(id=id).first()
        if not audience_record:
            return Response({'detail': 'Audience record not found.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = AudienceRecordStatusSerializer(audience_record, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(AudienceRecordSerializer(audience_record).data, status=status.HTTP_200_OK)

class AudienceImportView(AudienceBaseView, APIView):
    def post(self, request):
        org = request.active_organization
        if not org:
            return Response({'detail': 'No active organization context found.'}, status=status.HTTP_400_BAD_REQUEST)

        # Retrieve file or raw text
        csv_file = request.FILES.get('file')
        if not csv_file:
            raw_content = request.data.get('csv_data')
            if not raw_content:
                return Response(
                    {'detail': 'A CSV file or raw csv_data string is required.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            csv_io = io.StringIO(raw_content.strip())
        else:
            if not csv_file.name.endswith('.csv'):
                return Response(
                    {'detail': 'Uploaded file must be a .csv format file.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            try:
                decoded = csv_file.read().decode('utf-8-sig')
                csv_io = io.StringIO(decoded)
            except Exception:
                return Response(
                    {'detail': 'Failed to decode CSV file. Please ensure UTF-8 encoding.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        reader = csv.DictReader(csv_io)
        if not reader.fieldnames:
            return Response({'detail': 'CSV file is empty or missing headers.'}, status=status.HTTP_400_BAD_REQUEST)

        # Normalize header names (lowercase, stripped)
        fieldnames = [f.lower().strip() for f in reader.fieldnames]
        if 'email' not in fieldnames or 'full_name' not in fieldnames:
            return Response({
                'detail': 'CSV must contain at least "full_name" and "email" columns.',
                'detected_headers': reader.fieldnames
            }, status=status.HTTP_400_BAD_REQUEST)

        # Map header aliases
        total_rows = 0
        created_count = 0
        duplicate_count = 0
        skipped_count = 0
        linked_count = 0
        row_errors = []

        seen_emails_in_file = set()
        existing_org_emails = set(
            AudienceRecord.objects.filter(organization=org).values_list('email', flat=True)
        )

        records_to_create = []

        for idx, row in enumerate(reader, start=1):
            total_rows += 1
            # Normalize keys
            cleaned_row = {k.lower().strip(): (v.strip() if v else '') for k, v in row.items() if k}

            full_name = cleaned_row.get('full_name') or cleaned_row.get('name')
            email = cleaned_row.get('email', '').lower()

            if not email or not full_name:
                row_errors.append({
                    'row': idx,
                    'email': email,
                    'error': 'Missing required full_name or email'
                })
                skipped_count += 1
                continue

            if '@' not in email or '.' not in email:
                row_errors.append({
                    'row': idx,
                    'email': email,
                    'error': 'Invalid email format'
                })
                skipped_count += 1
                continue

            # In-file duplicate check
            if email in seen_emails_in_file:
                duplicate_count += 1
                skipped_count += 1
                row_errors.append({
                    'row': idx,
                    'email': email,
                    'error': 'Duplicate email found within the same CSV file'
                })
                continue
            seen_emails_in_file.add(email)

            # Database duplicate check
            if email in existing_org_emails:
                duplicate_count += 1
                skipped_count += 1
                row_errors.append({
                    'row': idx,
                    'email': email,
                    'error': 'Audience record already exists in this organization'
                })
                continue

            # Parse optional fields
            age_val = None
            raw_age = cleaned_row.get('age')
            if raw_age:
                try:
                    age_val = int(raw_age)
                except ValueError:
                    age_val = None

            # Recipient matching
            matched_recipient = None
            matching_recipients = Recipient.objects.filter(email=email, is_active=True)
            if matching_recipients.count() == 1:
                matched_recipient = matching_recipients.first()
                linked_count += 1

            record = AudienceRecord(
                organization=org,
                recipient=matched_recipient,
                full_name=full_name,
                email=email,
                phone=cleaned_row.get('phone', ''),
                age=age_val,
                gender=cleaned_row.get('gender', ''),
                occupation=cleaned_row.get('occupation', ''),
                preferred_language=cleaned_row.get('preferred_language') or cleaned_row.get('language') or 'English',
                state=cleaned_row.get('state', ''),
                district=cleaned_row.get('district', ''),
                city=cleaned_row.get('city', ''),
                is_active=True
            )
            records_to_create.append(record)
            existing_org_emails.add(email)

        # Bulk create in atomic transaction
        if records_to_create:
            with transaction.atomic():
                AudienceRecord.objects.bulk_create(records_to_create)
                created_count = len(records_to_create)

        return Response({
            'total_rows': total_rows,
            'created_count': created_count,
            'skipped_count': skipped_count,
            'duplicate_count': duplicate_count,
            'linked_count': linked_count,
            'error_count': len(row_errors),
            'row_errors': row_errors,
        }, status=status.HTTP_200_OK)

