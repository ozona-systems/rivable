"""What can go wrong. Everything raised on purpose is a RivableError."""


class RivableError(Exception):
    pass


class SignInError(RivableError):
    """Rivian didn't take the email, password or code, or the session has ended. Sign in again."""


class RefusedError(RivableError):
    """Rivian's cloud turned a request down before it got to the vehicle."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


class NotSetUpError(RivableError):
    """There's no phone key for this vehicle yet, or Rivian no longer lists it."""


class NotSupportedError(RivableError):
    """Rivian doesn't list this vehicle as able to do that."""
