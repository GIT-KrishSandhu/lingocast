import django_filters
from apps.audience.models import AudienceRecord

class AudienceRecordFilter(django_filters.FilterSet):
    min_age = django_filters.NumberFilter(field_name='age', lookup_expr='gte')
    max_age = django_filters.NumberFilter(field_name='age', lookup_expr='lte')
    preferred_language = django_filters.CharFilter(lookup_expr='iexact')
    state = django_filters.CharFilter(lookup_expr='iexact')
    district = django_filters.CharFilter(lookup_expr='iexact')
    city = django_filters.CharFilter(lookup_expr='iexact')
    gender = django_filters.CharFilter(lookup_expr='iexact')
    occupation = django_filters.CharFilter(lookup_expr='icontains')
    is_active = django_filters.BooleanFilter()

    class Meta:
        model = AudienceRecord
        fields = [
            'preferred_language',
            'state',
            'district',
            'city',
            'gender',
            'occupation',
            'is_active',
            'min_age',
            'max_age',
        ]

