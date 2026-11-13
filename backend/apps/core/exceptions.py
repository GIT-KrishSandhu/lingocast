from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

def custom_exception_handler(exc, context):
    """
    Standardized API exception response matching LingoCast API baseline:
    {
      "code": "VALIDATION_ERROR" | "AUTHENTICATION_FAILED" | ...,
      "detail": "Human-readable message",
      "field_errors": { "field": ["error message"] }
    }
    """
    response = exception_handler(exc, context)

    if response is not None:
        data = response.data
        formatted_data = {
            "code": getattr(exc, 'default_code', 'ERROR').upper(),
            "detail": "An error occurred during request processing.",
            "field_errors": {}
        }

        if isinstance(data, dict):
            if "detail" in data:
                formatted_data["detail"] = str(data["detail"])
            else:
                field_errors = {}
                for key, val in data.items():
                    if isinstance(val, list):
                        field_errors[key] = [str(item) for item in val]
                    else:
                        field_errors[key] = [str(val)]
                formatted_data["field_errors"] = field_errors
                formatted_data["detail"] = "Please correct the errors in the submitted form."
                formatted_data["code"] = "VALIDATION_ERROR"
        elif isinstance(data, list):
            formatted_data["detail"] = " ".join([str(d) for d in data])
        else:
            formatted_data["detail"] = str(data)

        response.data = formatted_data

    return response

