"""
Codex CLI Client - 主程序
通过 HTTP API 连接后端，轮询状态并提交动作
"""
import argparse
import logging
import time
import sys
import requests
from typing import Optional
from pathlib import Path

# 添加父目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.app.game.models import GameStateResponse, GameAction
from backend.codex_client.decision_engine import CodexDecisionEngine
from backend.codex_client.utils import format_state_summary
from backend.codex_client.config import CodexConfig

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class CodexClient:
    """Codex CLI 客户端"""
    
    def __init__(
        self,
        match_id: str,
        side: str,
        token: str,
        base_url: str = "http://localhost:8000",
        rules_dir: str = "backend/rules",
        poll_interval: float = 1.0,
        config: Optional[CodexConfig] = None
    ):
        """
        初始化 Codex 客户端
        
        Args:
            match_id: 对局 ID
            side: 阵营 (BLUE/RED)
            token: 认证令牌
            base_url: 后端 API 地址
            rules_dir: 游戏规则文档目录
            poll_interval: 轮询间隔（秒）
            config: Codex 配置（可选）
        """
        self.match_id = match_id
        self.side = side.upper()
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.poll_interval = poll_interval
        
        # 初始化决策引擎
        self.decision_engine = CodexDecisionEngine(rules_dir=rules_dir, config=config)
        
        logger.info(f"Codex 客户端已初始化")
        logger.info(f"  对局 ID: {match_id}")
        logger.info(f"  阵营: {self.side}")
        logger.info(f"  后端地址: {base_url}")
    
    def run(self):
        """主循环：轮询状态 -> 分析 -> 提交动作"""
        logger.info("开始运行 Codex 客户端...")
        
        last_turn = 0
        consecutive_errors = 0
        max_errors = 10
        
        while True:
            try:
                # 1. 获取当前状态
                state = self._fetch_state()
                
                if state is None:
                    consecutive_errors += 1
                    if consecutive_errors >= max_errors:
                        logger.error(f"连续 {max_errors} 次获取状态失败，退出")
                        break
                    time.sleep(self.poll_interval * 2)
                    continue
                
                consecutive_errors = 0  # 重置错误计数
                
                # 2. 检查游戏是否结束
                if state.phase == "END":
                    logger.info("游戏已结束")
                    self._print_final_result(state)
                    break
                
                # 3. 检查是否需要决策（新回合且未提交）
                current_turn = state.turn
                already_submitted = state.turn_state.get("self_submitted", False)
                
                if current_turn > last_turn and not already_submitted:
                    logger.info(f"\n{'='*60}")
                    logger.info(f"回合 {current_turn} 开始")
                    logger.info(f"{'='*60}")
                    
                    # 打印战场状态
                    logger.info(f"\n{format_state_summary(state)}")
                    
                    # 4. 分析并生成动作
                    actions = self.decision_engine.analyze_and_decide(state)
                    
                    # 5. 提交动作
                    success = self._submit_actions(actions)
                    
                    if success:
                        logger.info(f"✓ 回合 {current_turn} 动作已提交")
                        last_turn = current_turn
                    else:
                        logger.warning(f"✗ 回合 {current_turn} 动作提交失败")
                
                elif already_submitted and current_turn > last_turn:
                    logger.info(f"回合 {current_turn}: 等待对手提交...")
                    last_turn = current_turn
                
                # 6. 等待下次轮询
                time.sleep(self.poll_interval)
                
            except KeyboardInterrupt:
                logger.info("\n接收到中断信号，退出")
                break
            except Exception as e:
                logger.error(f"主循环出错: {e}", exc_info=True)
                consecutive_errors += 1
                if consecutive_errors >= max_errors:
                    logger.error(f"连续 {max_errors} 次错误，退出")
                    break
                time.sleep(self.poll_interval * 2)
    
    def _fetch_state(self) -> Optional[GameStateResponse]:
        """获取当前游戏状态"""
        try:
            url = f"{self.base_url}/api/state"
            params = {
                "match_id": self.match_id,
                "side": self.side,
                "token": self.token
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return GameStateResponse(**data)
            else:
                logger.error(f"获取状态失败: HTTP {response.status_code}, {response.text}")
                return None
        
        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求失败: {e}")
            return None
        except Exception as e:
            logger.error(f"解析状态失败: {e}")
            return None
    
    def _submit_actions(self, actions: list[GameAction]) -> bool:
        """提交动作到后端"""
        try:
            url = f"{self.base_url}/api/action"
            params = {
                "match_id": self.match_id,
                "side": self.side,
                "token": self.token
            }
            
            # 转换为 JSON
            actions_data = [action.model_dump() for action in actions]
            
            logger.info(f"提交动作: {actions_data}")
            
            response = requests.post(
                url,
                params=params,
                json=actions_data,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("accepted"):
                    logger.info(f"动作已接受，服务器回合: {result.get('server_turn')}")
                    return True
                else:
                    logger.warning(f"动作被拒绝: {result.get('errors')}")
                    return False
            else:
                logger.error(f"提交动作失败: HTTP {response.status_code}, {response.text}")
                return False
        
        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求失败: {e}")
            return False
        except Exception as e:
            logger.error(f"提交动作出错: {e}")
            return False
    
    def _print_final_result(self, state: GameStateResponse):
        """打印最终结果"""
        logger.info("\n" + "="*60)
        logger.info("游戏结束")
        logger.info("="*60)
        logger.info(f"最终回合: {state.turn}")
        logger.info(f"我方 VP: {state.self.vp}")
        logger.info(f"我方基地 HP: {state.self.base.hp}")
        
        if state.self.vp >= 100:
            logger.info("🎉 胜利！（VP 达到 100）")
        elif state.self.base.hp <= 0:
            logger.info("💀 失败（基地被摧毁）")
        else:
            logger.info("游戏结束（达到最大回合数）")
        logger.info("="*60)


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="Codex CLI Client for Shadow Relay")
    parser.add_argument("--match-id", required=True, help="对局 ID")
    parser.add_argument("--side", required=True, choices=["BLUE", "RED"], help="阵营")
    parser.add_argument("--token", required=True, help="认证令牌")
    parser.add_argument("--base-url", default="http://localhost:8000", help="后端 API 地址")
    parser.add_argument("--rules-dir", default="backend/rules", help="规则文档目录")
    parser.add_argument("--poll-interval", type=float, default=1.0, help="轮询间隔（秒）")
    parser.add_argument("--verbose", action="store_true", help="详细日志")
    
    # Codex 配置参数
    parser.add_argument("--codex-command", default="codex", help="Codex CLI 命令名称")
    parser.add_argument("--model", default="gpt-5.2-medium", help="Codex 模型")
    parser.add_argument("--timeout", type=int, default=30, help="Codex 超时（秒）")
    parser.add_argument("--max-tokens", type=int, default=1000, help="最大 tokens")
    parser.add_argument("--temperature", type=float, default=0.3, help="温度（0-1）")
    parser.add_argument("--max-retries", type=int, default=2, help="最大重试次数")
    parser.add_argument("--no-fallback", action="store_true", help="禁用降级策略")
    parser.add_argument("--no-log", action="store_true", help="禁用决策日志")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 创建配置
    config = CodexConfig(
        codex_command=args.codex_command,
        model=args.model,
        timeout=args.timeout,
        max_tokens=args.max_tokens,
        temperature=args.temperature,
        max_retries=args.max_retries,
        enable_fallback=not args.no_fallback,
        enable_decision_log=not args.no_log
    )
    
    # 创建并运行客户端
    client = CodexClient(
        match_id=args.match_id,
        side=args.side,
        token=args.token,
        base_url=args.base_url,
        rules_dir=args.rules_dir,
        poll_interval=args.poll_interval,
        config=config
    )
    
    try:
        client.run()
    except Exception as e:
        logger.error(f"客户端运行失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

