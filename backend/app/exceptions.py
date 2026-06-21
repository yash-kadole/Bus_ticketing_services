class AppError(Exception):
    """Base application exception for all domain-specific errors."""
    def __init__(self, message: str, status_code: int = 400, error_code: str = "BAD_REQUEST"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code

class BookingError(AppError):
    """Raised when booking or cancellation business constraints are violated."""
    def __init__(self, message: str):
        super().__init__(message=message, status_code=400, error_code="BOOKING_FAILED")

class AuthError(AppError):
    """Raised when authentication fails or permission is denied."""
    def __init__(self, message: str, status_code: int = 401, error_code: str = "AUTH_FAILED"):
        super().__init__(message=message, status_code=status_code, error_code=error_code)

class NotFoundError(AppError):
    """Raised when a requested resource is not found in the database."""
    def __init__(self, message: str):
        super().__init__(message=message, status_code=404, error_code="NOT_FOUND")
