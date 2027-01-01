from rest_framework import status
from rest_framework.exceptions import APIException

from api.services.srs_generator import GenerationError, GeneratorNotConfigured


class AIFailed(APIException):
    status_code = status.HTTP_502_BAD_GATEWAY


class AINotConfigured(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


def ask_ai(generate, *args):
    """Run a generator and turn its errors into HTTP answers."""
    try:
        return generate(*args)
    except GeneratorNotConfigured as error:
        raise AINotConfigured(str(error)) from error
    except GenerationError as error:
        raise AIFailed(str(error)) from error
