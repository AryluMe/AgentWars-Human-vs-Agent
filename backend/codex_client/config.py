"""
Codex CLI 配置管理
"""
import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class CodexConfig:
    """Codex CLI 配置"""
    
    # Codex CLI 命令
    codex_command: str = "codex"
    
    # 模型选择（根据你的 Codex 账户支持的模型调整）
    # ChatGPT 账户默认支持: "gpt-5.2"
    # 其他可能选项: "gpt-4-turbo", "claude-sonnet-4"
    model: str = "gpt-5.2"
    
    # 超时设置（秒）
    timeout: int = 30
    
    # 最大 tokens
    max_tokens: int = 1000
    
    # 温度（0-1，越低越确定性）
    temperature: float = 0.3
    
    # 重试次数
    max_retries: int = 2
    
    # 是否启用降级策略
    enable_fallback: bool = True
    
    # 是否记录决策日志
    enable_decision_log: bool = True
    
    # 决策日志目录
    decision_log_dir: str = "logs/codex_decisions"
    
    @classmethod
    def from_env(cls) -> "CodexConfig":
        """从环境变量加载配置"""
        return cls(
            codex_command=os.getenv("CODEX_COMMAND", "codex"),
            model=os.getenv("CODEX_MODEL", "gpt-5.2"),
            timeout=int(os.getenv("CODEX_TIMEOUT", "30")),
            max_tokens=int(os.getenv("CODEX_MAX_TOKENS", "1000")),
            temperature=float(os.getenv("CODEX_TEMPERATURE", "0.3")),
            max_retries=int(os.getenv("CODEX_MAX_RETRIES", "2")),
            enable_fallback=os.getenv("CODEX_ENABLE_FALLBACK", "true").lower() == "true",
            enable_decision_log=os.getenv("CODEX_ENABLE_LOG", "true").lower() == "true",
            decision_log_dir=os.getenv("CODEX_LOG_DIR", "logs/codex_decisions")
        )


# 全局默认配置
DEFAULT_CONFIG = CodexConfig()

