from django.db.models import Q
from rest_framework.exceptions import ValidationError

ALLOWED_FIELDS = {
    'age': {
        'type': int,
        'operators': {'exact', 'gte', 'lte', 'gt', 'lt'},
    },
    'gender': {
        'type': str,
        'operators': {'exact', 'iexact'},
    },
    'occupation': {
        'type': str,
        'operators': {'exact', 'iexact', 'icontains'},
    },
    'preferred_language': {
        'type': str,
        'operators': {'exact', 'iexact', 'in'},
    },
    'state': {
        'type': str,
        'operators': {'exact', 'iexact', 'in'},
    },
    'district': {
        'type': str,
        'operators': {'exact', 'iexact', 'icontains'},
    },
    'city': {
        'type': str,
        'operators': {'exact', 'iexact', 'icontains'},
    },
    'is_active': {
        'type': bool,
        'operators': {'exact'},
    },
}

def validate_and_build_q_object(criteria: dict) -> Q:
    """
    Validates criteria JSON structure and builds a safe Django Q object.
    Expected format:
    {
        "operator": "AND" | "OR",
        "conditions": [
            {
                "field": "preferred_language",
                "operator": "iexact",
                "value": "Hindi"
            }
        ]
    }
    """
    if not isinstance(criteria, dict):
        raise ValidationError({'criteria': 'Criteria must be a valid JSON object.'})

    group_op = criteria.get('operator', 'AND').upper()
    if group_op not in {'AND', 'OR'}:
        raise ValidationError({'operator': 'Operator must be either "AND" or "OR".'})

    conditions = criteria.get('conditions', [])
    if not isinstance(conditions, list):
        raise ValidationError({'conditions': 'Conditions must be a list of rule objects.'})

    if not conditions:
        return Q()

    combined_q = None

    for idx, cond in enumerate(conditions):
        if not isinstance(cond, dict):
            raise ValidationError({'conditions': f'Condition {idx} must be a dictionary.'})

        field = cond.get('field')
        op = cond.get('operator', 'exact')
        val = cond.get('value')

        if not field or field not in ALLOWED_FIELDS:
            raise ValidationError({
                'conditions': f'Condition {idx}: Field "{field}" is not allowed. Allowed fields: {list(ALLOWED_FIELDS.keys())}'
            })

        field_config = ALLOWED_FIELDS[field]
        if op not in field_config['operators']:
            raise ValidationError({
                'conditions': f'Condition {idx}: Operator "{op}" is invalid for field "{field}". Allowed: {list(field_config["operators"])}'
            })

        # Validate and coerce value
        expected_type = field_config['type']
        if expected_type == int:
            try:
                coerced_val = int(val)
            except (ValueError, TypeError):
                raise ValidationError({'conditions': f'Condition {idx}: Value for {field} must be an integer.'})
        elif expected_type == bool:
            if isinstance(val, bool):
                coerced_val = val
            elif str(val).lower() in {'true', '1'}:
                coerced_val = True
            elif str(val).lower() in {'false', '0'}:
                coerced_val = False
            else:
                raise ValidationError({'conditions': f'Condition {idx}: Value for {field} must be a boolean.'})
        elif op == 'in':
            if isinstance(val, list):
                coerced_val = [str(v).strip() for v in val if str(v).strip()]
            elif isinstance(val, str):
                coerced_val = [v.strip() for v in val.split(',') if v.strip()]
            else:
                raise ValidationError({'conditions': f'Condition {idx}: Value for operator "in" must be a list or comma-separated string.'})
        else:
            if val is None:
                raise ValidationError({'conditions': f'Condition {idx}: Value cannot be null.'})
            coerced_val = str(val).strip()

        # Build individual Q lookup
        lookup = f"{field}__{op}" if op != 'exact' else field
        current_q = Q(**{lookup: coerced_val})

        if combined_q is None:
            combined_q = current_q
        else:
            if group_op == 'AND':
                combined_q &= current_q
            else:
                combined_q |= current_q

    return combined_q if combined_q is not None else Q()

