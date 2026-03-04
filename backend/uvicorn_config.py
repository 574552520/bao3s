"""
Uvicorn 自定义配置
增加请求大小限制，避免 431 错误
"""

# HTTP 相关配置
MAX_HEADER_SIZE = 128 * 1024  # 128KB (默认是 16KB)
MAX_BODY_SIZE = 50 * 1024 * 1024  # 50MB

# 连接配置
TIMEOUT_KEEP_ALIVE = 120  # 120秒
LIMIT_CONCURRENCY = 1000  # 最大并发连接数
LIMIT_MAX_REQUESTS = 10000  # 最大请求数
