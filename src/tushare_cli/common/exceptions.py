"""统一异常体系."""


class TushareCliError(Exception):
    """基础异常."""


class ConfigError(TushareCliError):
    """配置错误."""


class TokenMissingError(ConfigError):
    """token 未配置."""


class ApiError(TushareCliError):
    """Tushare API 调用错误."""


class HttpError(TushareCliError):
    """HTTP 通信错误."""
