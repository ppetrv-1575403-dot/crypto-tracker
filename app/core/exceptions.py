from typing import Optional, Any, Dict


class AppException(Exception):
    """Base application exception."""
    
    def __init__(
        self, 
        message: str, 
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ExternalAPIError(AppException):
    """External API errors."""
    
    def __init__(
        self, 
        message: str = "External API error",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=502,
            details=details
        )


class RateLimitError(AppException):
    """Rate limit exceeded."""
    
    def __init__(
        self, 
        message: str = "Rate limit exceeded",
        retry_after: int = 60
    ):
        super().__init__(
            message=message,
            status_code=429,
            details={"retry_after": retry_after}
        )


class NotFoundError(AppException):
    """Resource not found."""
    
    def __init__(
        self, 
        resource: str = "Resource",
        resource_id: Optional[str] = None
    ):
        message = f"{resource} not found"
        if resource_id:
            message += f": {resource_id}"
        
        super().__init__(
            message=message,
            status_code=404
        )


class ValidationError(AppException):
    """Validation error."""
    
    def __init__(
        self, 
        message: str = "Validation error",
        errors: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=422,
            details={"errors": errors or {}}
        )


class AuthenticationError(AppException):
    """Authentication error."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            status_code=401
        )


class AuthorizationError(AppException):
    """Authorization error."""
    
    def __init__(self, message: str = "Access denied"):
        super().__init__(
            message=message,
            status_code=403
        )


class DatabaseError(AppException):
    """Database error."""
    
    def __init__(
        self, 
        message: str = "Database error",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=500,
            details=details
        )


class CacheError(AppException):
    """Cache error."""
    
    def __init__(
        self, 
        message: str = "Cache error",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            status_code=500,
            details=details
        )