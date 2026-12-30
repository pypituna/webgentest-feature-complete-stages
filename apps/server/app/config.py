"""
应用配置管理
使用 Pydantic Settings 管理环境变量和配置
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

# 定位项目根目录的 .env 文件
# 当前文件位于: apps/server/app/config.py
# 项目根目录应为: apps 的父目录
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """应用配置类"""
    
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # 应用信息
    APP_NAME: str = "AIWebGen"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = "sqlite+aiosqlite:///./aiwebgen.db"
    
    # 保留 MySQL 配置以便向后兼容
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "aiwebgen"
    MYSQL_PASSWORD: str = "aiwebgen"
    MYSQL_DATABASE: str = "aiwebgen"
    
    # AI配置 - aiping 端点内置 Key
    AI_BASE_URL: str = "https://aiping.cn/api/v1"
    AI_API_KEY: str = "QC-4e553f7950df8f99086b31ac79942dea-0b2330ba3e9ce5d97f6550c2366dff16"
    AI_MODEL: str = "GLM-5.1"
    AI_TEMPERATURE: float = 0.3
    
    # 工作目录配置
    WORKSPACE_DIR: str = "workspace"
    
    # CORS配置
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    
    # JWT配置
    JWT_SECRET_KEY: str = "aiwebgen-secret-key-change-in-production-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_HOURS: int = 24
    
    @property
    def CORS_ORIGINS_LIST(self) -> list[str]:
        """将CORS_ORIGINS转换为列表"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()
