"""The app's own errors, and the status code each one is answered with."""

from functools import wraps

from fastapi.responses import JSONResponse


class NotFoundError(LookupError):
    """The request names a group that does not exist. Answered with 404."""


class InvalidRequestError(ValueError):
    """The request breaks a rule in SPEC.md. Answered with 422."""


def swallow(fn):
    """Answer the app's own errors with 404 or 422. Other errors surface."""

    @wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except NotFoundError as error:
            return _refuse(404, error)
        except InvalidRequestError as error:
            return _refuse(422, error)

    return inner


def _refuse(status, error):
    """A JSON error response that says what was wrong."""
    return JSONResponse(status_code=status, content={"detail": str(error)})
