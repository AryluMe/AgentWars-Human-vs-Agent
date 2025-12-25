"""
Codex Bridge - 管理 Codex CLI 子进程
"""
import subprocess
import sys
import logging
import threading
from typing import Optional, Dict
from pathlib import Path

logger = logging.getLogger(__name__)


class CodexBridge:
    """管理 Codex CLI 子进程的桥接层"""
    
    def __init__(self):
        """初始化 Codex Bridge"""
        self.processes: Dict[str, subprocess.Popen] = {}
        self.monitor_threads: Dict[str, threading.Thread] = {}
        logger.info("Codex Bridge 已初始化")
    
    def start_codex_bot(
        self,
        match_id: str,
        side: str,
        token: str,
        base_url: str = "http://localhost:8000",
        rules_dir: str = "backend/rules"
    ) -> subprocess.Popen:
        """
        启动 Codex CLI 作为子进程
        
        Args:
            match_id: 对局 ID
            side: 阵营 (BLUE/RED)
            token: 认证令牌
            base_url: 后端 API 地址
            rules_dir: 规则文档目录
        
        Returns:
            子进程对象
        """
        # 检查是否已存在进程
        proc_key = f"{match_id}_{side}"
        if proc_key in self.processes:
            old_proc = self.processes[proc_key]
            if old_proc.poll() is None:  # 进程仍在运行
                logger.warning(f"Codex Bot 已在运行: {proc_key}")
                return old_proc
            else:
                # 旧进程已结束，清理
                self._cleanup_process(proc_key)
        
        # 构建命令
        cmd = [
            sys.executable,  # Python 解释器
            "-m", "backend.codex_client.cli",
            "--match-id", match_id,
            "--side", side,
            "--token", token,
            "--base-url", base_url,
            "--rules-dir", rules_dir
        ]
        
        logger.info(f"启动 Codex Bot: {' '.join(cmd)}")
        
        try:
            # 启动子进程
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1  # 行缓冲
            )
            
            # 保存进程引用
            self.processes[proc_key] = proc
            
            # 启动监控线程
            monitor_thread = threading.Thread(
                target=self._monitor_process,
                args=(proc_key, proc),
                daemon=True
            )
            monitor_thread.start()
            self.monitor_threads[proc_key] = monitor_thread
            
            logger.info(f"✓ Codex Bot 已启动: {proc_key} (PID: {proc.pid})")
            return proc
        
        except Exception as e:
            logger.error(f"启动 Codex Bot 失败: {e}", exc_info=True)
            raise
    
    def stop_codex_bot(self, match_id: str, side: str) -> bool:
        """
        停止 Codex CLI 子进程
        
        Args:
            match_id: 对局 ID
            side: 阵营
        
        Returns:
            是否成功停止
        """
        proc_key = f"{match_id}_{side}"
        
        if proc_key not in self.processes:
            logger.warning(f"未找到 Codex Bot 进程: {proc_key}")
            return False
        
        proc = self.processes[proc_key]
        
        try:
            if proc.poll() is None:  # 进程仍在运行
                logger.info(f"正在停止 Codex Bot: {proc_key} (PID: {proc.pid})")
                proc.terminate()
                
                # 等待进程结束（最多 5 秒）
                try:
                    proc.wait(timeout=5)
                    logger.info(f"✓ Codex Bot 已停止: {proc_key}")
                except subprocess.TimeoutExpired:
                    logger.warning(f"Codex Bot 未响应 SIGTERM，强制终止: {proc_key}")
                    proc.kill()
                    proc.wait()
            
            # 清理
            self._cleanup_process(proc_key)
            return True
        
        except Exception as e:
            logger.error(f"停止 Codex Bot 失败: {e}", exc_info=True)
            return False
    
    def get_process_status(self, match_id: str, side: str) -> dict:
        """
        获取 Codex Bot 进程状态
        
        Returns:
            状态字典: {"running": bool, "pid": int, "returncode": int}
        """
        proc_key = f"{match_id}_{side}"
        
        if proc_key not in self.processes:
            return {"running": False, "pid": None, "returncode": None}
        
        proc = self.processes[proc_key]
        returncode = proc.poll()
        
        return {
            "running": returncode is None,
            "pid": proc.pid,
            "returncode": returncode
        }
    
    def list_all_processes(self) -> Dict[str, dict]:
        """列出所有 Codex Bot 进程"""
        result = {}
        for proc_key, proc in self.processes.items():
            returncode = proc.poll()
            result[proc_key] = {
                "running": returncode is None,
                "pid": proc.pid,
                "returncode": returncode
            }
        return result
    
    def _monitor_process(self, proc_key: str, proc: subprocess.Popen):
        """
        监控子进程输出（在独立线程中运行）
        
        Args:
            proc_key: 进程标识
            proc: 子进程对象
        """
        logger.info(f"开始监控 Codex Bot 输出: {proc_key}")
        
        try:
            # 读取 stdout
            for line in proc.stdout:
                if line:
                    logger.info(f"[Codex {proc_key}] {line.rstrip()}")
            
            # 读取 stderr
            for line in proc.stderr:
                if line:
                    logger.error(f"[Codex {proc_key} ERROR] {line.rstrip()}")
            
            # 等待进程结束
            returncode = proc.wait()
            logger.info(f"Codex Bot 进程已结束: {proc_key} (返回码: {returncode})")
        
        except Exception as e:
            logger.error(f"监控 Codex Bot 进程出错: {proc_key}, {e}", exc_info=True)
    
    def _cleanup_process(self, proc_key: str):
        """清理进程资源"""
        if proc_key in self.processes:
            del self.processes[proc_key]
        if proc_key in self.monitor_threads:
            del self.monitor_threads[proc_key]
    
    def cleanup_all(self):
        """清理所有 Codex Bot 进程"""
        logger.info("清理所有 Codex Bot 进程...")
        
        for proc_key in list(self.processes.keys()):
            match_id, side = proc_key.split("_", 1)
            self.stop_codex_bot(match_id, side)
        
        logger.info("✓ 所有 Codex Bot 进程已清理")


# 全局单例
_codex_bridge_instance: Optional[CodexBridge] = None


def get_codex_bridge() -> CodexBridge:
    """获取全局 Codex Bridge 单例"""
    global _codex_bridge_instance
    if _codex_bridge_instance is None:
        _codex_bridge_instance = CodexBridge()
    return _codex_bridge_instance

