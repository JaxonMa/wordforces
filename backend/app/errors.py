# AI 辅助生成，见根目录 README.md
"""统一错误体。"""

STATUS_BY_CODE = {
    "VALIDATION_ERROR": 400,
    "UNAUTHORIZED": 401,
    "INVALID_CREDENTIALS": 401,
    "RATING_TOO_LOW": 403,
    "PLACEMENT_REQUIRED": 403,
    "NOT_FOUND": 404,
    "USERNAME_TAKEN": 409,
    "SESSION_ALREADY_FINISHED": 409,
    "DUPLICATE_SUBMISSION": 409,
    "SHADOW_UNAVAILABLE": 409,
    "AI_SERVICE_UNAVAILABLE": 503,
    "INTERNAL_ERROR": 500,
}


class AppError(Exception):
    def __init__(self, code: str, message: str, details=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details
        self.status_code = STATUS_BY_CODE[code]


def error_body(code: str, message: str, details=None) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}
