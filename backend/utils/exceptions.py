from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        error_data = {
            'success': False,
            'message': _get_error_message(response.data),
            'errors': response.data,
            'status_code': response.status_code,
        }
        response.data = error_data
    else:
        logger.exception('Unhandled exception', exc_info=exc)
        response = Response(
            {
                'success': False,
                'message': 'An unexpected error occurred.',
                'status_code': 500,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response


def _get_error_message(data):
    if isinstance(data, dict):
        for key in ('detail', 'non_field_errors', 'message'):
            if key in data:
                val = data[key]
                if isinstance(val, list):
                    return str(val[0])
                return str(val)
        first_val = next(iter(data.values()), None)
        if first_val:
            if isinstance(first_val, list):
                return str(first_val[0])
            return str(first_val)
    if isinstance(data, list):
        return str(data[0])
    return str(data)
