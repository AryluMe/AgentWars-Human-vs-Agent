"""
Codex Decision Engine - 调用 Codex API 分析战场并生成决策
"""
import json
import logging
import subprocess
import tempfile
import os
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from backend.app.game.models import GameStateResponse, GameAction
from .utils import format_state_summary, validate_actions
from .config import CodexConfig, DEFAULT_CONFIG

logger = logging.getLogger(__name__)


class CodexDecisionEngine:
    """封装 Codex API 调用的决策引擎"""
    
    def __init__(self, rules_dir: str = "backend/rules", config: Optional[CodexConfig] = None):
        """
        初始化决策引擎
        
        Args:
            rules_dir: 游戏规则文档目录
            config: Codex 配置（可选，默认使用全局配置）
        """
        self.rules_dir = Path(rules_dir)
        self.config = config or DEFAULT_CONFIG
        self.game_rules = self._load_game_rules()
        self.action_schema = self._load_action_schema()
        self.examples = self._load_examples()
        
        # 创建决策日志目录
        if self.config.enable_decision_log:
            self.log_dir = Path(self.config.decision_log_dir)
            self.log_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Codex 决策引擎已初始化")
        logger.info(f"  规则目录: {rules_dir}")
        logger.info(f"  模型: {self.config.model}")
        logger.info(f"  超时: {self.config.timeout}s")
        logger.info(f"  降级策略: {'启用' if self.config.enable_fallback else '禁用'}")
    
    def _load_game_rules(self) -> str:
        """加载游戏规则文档"""
        rules_path = self.rules_dir / "game_rules.md"
        if not rules_path.exists():
            logger.warning(f"规则文档不存在: {rules_path}")
            return "规则文档未找到"
        
        with open(rules_path, "r", encoding="utf-8") as f:
            return f.read()
    
    def _load_action_schema(self) -> dict:
        """加载动作定义 Schema"""
        schema_path = self.rules_dir / "action_schema.json"
        if not schema_path.exists():
            logger.warning(f"Schema 文档不存在: {schema_path}")
            return {}
        
        with open(schema_path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def _load_examples(self) -> List[dict]:
        """加载战术示例"""
        examples_path = self.rules_dir / "examples.jsonl"
        if not examples_path.exists():
            logger.warning(f"示例文档不存在: {examples_path}")
            return []
        
        examples = []
        with open(examples_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    examples.append(json.loads(line))
        return examples
    
    def analyze_and_decide(self, state: GameStateResponse) -> List[GameAction]:
        """
        分析战场状态并生成动作决策
        
        Args:
            state: 当前游戏状态（Fog 裁剪后）
        
        Returns:
            动作列表
        """
        logger.info(f"开始分析回合 {state.turn} 的战场状态")
        
        # 1. 构建 Codex prompt
        prompt = self._build_prompt(state)
        
        # 2. 调用 Codex API
        response_text = None
        codex_success = False
        
        try:
            response_text = self._call_codex_api(prompt)
            codex_success = True
        except Exception as e:
            logger.error(f"调用 Codex CLI 失败: {e}")
            if not self.config.enable_fallback:
                raise  # 如果禁用降级策略，直接抛出异常
            logger.warning("使用降级策略...")
        
        # 3. 解析响应或使用降级策略
        actions = None
        decision_source = "fallback"
        
        if codex_success and response_text:
            try:
                actions = self._parse_codex_response(response_text)
                decision_source = "codex"
                logger.info(f"✓ Codex 生成 {len(actions)} 个动作")
            except Exception as e:
                logger.error(f"解析 Codex 响应失败: {e}")
                if not self.config.enable_fallback:
                    raise
                logger.warning("使用降级策略...")
        
        # 降级策略
        if actions is None:
            actions = self._fallback_strategy(state)
            logger.info(f"✓ 降级策略生成 {len(actions)} 个动作")
        
        # 4. 记录决策日志
        if self.config.enable_decision_log:
            self._log_decision(state, prompt, response_text, actions, decision_source)
        
        return actions
    
    def _build_prompt(self, state: GameStateResponse) -> str:
        """构建发送给 Codex 的 prompt"""
        
        # 选择相关示例（基于当前局势）
        relevant_examples = self._select_relevant_examples(state)
        examples_text = "\n\n".join([
            f"场景: {ex['scenario']}\n推荐动作: {json.dumps(ex['recommended_actions'], ensure_ascii=False)}\n原因: {ex['reasoning']}"
            for ex in relevant_examples[:3]  # 只取前 3 个
        ])
        
        prompt = f"""你是一个回合制策略游戏 AI，需要分析当前战场并给出动作指令。

## 游戏规则摘要
- 胜利条件: 先达到 100 VP，或摧毁敌方基地，或 30 回合后高 VP 者胜
- 得分方式: 
  1. 交付圣物 +30 VP
  2. 占领信标 2 回合后每回合 +6 VP
  3. 摧毁敌方基地立即获胜
- 单位属性:
  - Scout: HP 30, 攻击 10, 视野 5（适合侦察和运圣物）
  - Raider: HP 50, 攻击 15, 视野 3（适合战斗）
- 可用动作: MOVE, ATTACK, GATHER, PICKUP, DELIVER, DROP, PING, USE_SMOKE, USE_REPAIR, WAIT
- 战术动作消耗资源: PING (1 res), USE_SMOKE (2 res), USE_REPAIR (2 res)
- 约束: 
  - 每单位每回合 1 个动作
  - 携带圣物不能 ATTACK，视野 -2
  - MOVE/ATTACK 只能相邻格（曼哈顿距离 1）

## 当前战场状态
{format_state_summary(state)}

## 战术示例参考
{examples_text}

## 任务
分析战场，制定本回合策略，返回 JSON 格式的动作列表。

## 决策要点
1. **优先级**:
   - 紧急: 基地 HP < 30 → 防守; 携带圣物且相邻基地 → DELIVER; 单位 HP < 15 → 撤退
   - 重要: 圣物可拾取 → PICKUP; 信标无人 → 占领; 敌方相邻 → 评估 ATTACK
   - 常规: 探索、采集资源、优化站位
2. **风险评估**: 避免单位无谓牺牲，保护携带圣物的单位
3. **资源管理**: 保留资源用于关键战术动作（PING 侦察、SMOKE 掩护、REPAIR 续航）

## 输出格式（严格 JSON，不要添加任何解释文字）
```json
[
  {{"type": "MOVE", "unitId": "1", "target": {{"x": 6, "y": 6}}}},
  {{"type": "ATTACK", "unitId": "2", "target": {{"x": 10, "y": 7}}}}
]
```

请直接输出 JSON 数组，不要添加任何其他文字。
"""
        return prompt
    
    def _select_relevant_examples(self, state: GameStateResponse) -> List[dict]:
        """根据当前局势选择相关示例"""
        relevant = []
        
        # 检查各种场景
        has_relic = any(unit.carrying for unit in state.self.units)
        relic_visible = state.public["relic"]["pos"] is not None
        base_low_hp = state.self.base.hp < 60
        low_resources = state.self.res < 3
        
        for example in self.examples:
            scenario = example["scenario"]
            
            # 匹配场景
            if has_relic and "圣物" in scenario and "运送" in scenario:
                relevant.append(example)
            elif relic_visible and "拾取" in scenario:
                relevant.append(example)
            elif base_low_hp and "防守" in scenario:
                relevant.append(example)
            elif low_resources and "资源" in scenario:
                relevant.append(example)
            elif state.turn <= 3 and "开局" in scenario:
                relevant.append(example)
        
        # 如果没有特别匹配的，返回通用示例
        if not relevant:
            relevant = self.examples[:5]
        
        return relevant
    
    def _call_codex_api(self, prompt: str) -> str:
        """
        调用本地 Codex CLI
        
        命令格式：codex --model gpt-5.2-medium --max-tokens 1000 --temperature 0.3 < prompt.txt
        或：echo "prompt" | codex --model gpt-5.2-medium ...
        
        返回：JSON 格式的动作列表
        """
        last_error = None
        
        # 重试机制
        for attempt in range(1, self.config.max_retries + 1):
            # 创建临时文件存储 prompt
            with tempfile.NamedTemporaryFile(
                mode='w', 
                suffix='.txt', 
                delete=False, 
                encoding='utf-8'
            ) as f:
                f.write(prompt)
                prompt_file = f.name
            
            try:
                logger.info(f"调用 Codex CLI (尝试 {attempt}/{self.config.max_retries})...")
                
                # 构建命令参数（根据 codex --help 的实际参数）
                # 使用 exec 子命令进行非交互式调用，并通过 -c 配置参数
                cmd = [
                    self.config.codex_command,
                    "exec",  # 非交互模式
                    "-m", self.config.model,
                    "-c", f"max_tokens={self.config.max_tokens}",
                    "-c", f"temperature={self.config.temperature}",
                    "--dangerously-bypass-approvals-and-sandbox"  # 自动执行，无需确认
                ]
                
                # Windows 下开启 shell=True 以确保能找到 codex.cmd/bat
                use_shell = os.name == 'nt'
                
                # 调用 Codex CLI
                start_time = time.time()
                
                # 通过 stdin 传递 prompt
                result = subprocess.run(
                    cmd,
                    input=prompt,
                    capture_output=True,
                    text=True,
                    timeout=self.config.timeout,
                    check=True,
                    encoding='utf-8',
                    shell=use_shell
                )
                
                elapsed = time.time() - start_time
                
                # 获取输出
                response_text = result.stdout.strip()
                
                if not response_text:
                    raise ValueError("Codex CLI 返回空响应")
                
                logger.info(f"✓ Codex CLI 调用成功（耗时 {elapsed:.2f}s）")
                logger.debug(f"Codex 响应: {response_text[:200]}...")
                
                return response_text
            
            except subprocess.TimeoutExpired as e:
                last_error = f"Codex CLI 超时（{self.config.timeout}s）"
                logger.warning(f"✗ {last_error}，尝试 {attempt}/{self.config.max_retries}")
                if attempt < self.config.max_retries:
                    time.sleep(1)  # 等待 1 秒后重试
            
            except subprocess.CalledProcessError as e:
                last_error = f"Codex CLI 返回错误码 {e.returncode}: {e.stderr[:200]}"
                logger.warning(f"✗ {last_error}")
                if attempt < self.config.max_retries:
                    time.sleep(1)
            
            except FileNotFoundError:
                last_error = f"未找到命令 '{self.config.codex_command}'，请确保 Codex CLI 已安装并在 PATH 中"
                logger.error(last_error)
                raise RuntimeError(last_error)
            
            except Exception as e:
                last_error = f"Codex CLI 调用异常: {type(e).__name__}: {str(e)}"
                logger.warning(f"✗ {last_error}")
                if attempt < self.config.max_retries:
                    time.sleep(1)
            
            finally:
                # 清理临时文件
                if os.path.exists(prompt_file):
                    os.unlink(prompt_file)
        
        # 所有重试都失败
        logger.error(f"Codex CLI 调用失败（已重试 {self.config.max_retries} 次）: {last_error}")
        raise RuntimeError(last_error)
    
    def _parse_codex_response(self, response_text: str) -> List[GameAction]:
        """解析 Codex 返回的 JSON"""
        # 清理可能的额外文字
        response_text = response_text.strip()
        
        # 尝试提取 JSON 部分（如果 Codex 输出了额外文字）
        if "```json" in response_text:
            start = response_text.find("```json") + 7
            end = response_text.find("```", start)
            response_text = response_text[start:end].strip()
        elif "```" in response_text:
            start = response_text.find("```") + 3
            end = response_text.find("```", start)
            response_text = response_text[start:end].strip()
        
        # 解析 JSON
        actions_data = json.loads(response_text)
        
        # 验证格式
        valid, error_msg = validate_actions(actions_data)
        if not valid:
            raise ValueError(f"动作格式验证失败: {error_msg}")
        
        # 转换为 GameAction 对象
        actions = [GameAction(**action) for action in actions_data]
        
        return actions
    
    def _fallback_strategy(self, state: GameStateResponse) -> List[GameAction]:
        """
        降级策略：当 Codex API 失败时使用的简单规则
        """
        logger.info("使用降级策略生成动作")
        actions = []
        
        for unit in state.self.units:
            # 如果携带圣物且相邻基地，交付
            if unit.carrying:
                if abs(unit.pos.x - state.self.base.pos.x) + abs(unit.pos.y - state.self.base.pos.y) == 1:
                    actions.append(GameAction(type="DELIVER", unitId=unit.id))
                else:
                    # 朝基地移动
                    dx = 1 if state.self.base.pos.x > unit.pos.x else -1 if state.self.base.pos.x < unit.pos.x else 0
                    dy = 1 if state.self.base.pos.y > unit.pos.y else -1 if state.self.base.pos.y < unit.pos.y else 0
                    
                    if dx != 0:
                        target_x = unit.pos.x + dx
                        target_y = unit.pos.y
                    elif dy != 0:
                        target_x = unit.pos.x
                        target_y = unit.pos.y + dy
                    else:
                        continue
                    
                    actions.append(GameAction(
                        type="MOVE",
                        unitId=unit.id,
                        target={"x": target_x, "y": target_y}
                    ))
            else:
                # 如果是 Scout 且圣物可见，朝圣物移动
                if unit.type == "Scout" and state.public["relic"]["pos"]:
                    relic_pos = state.public["relic"]["pos"]
                    
                    # 如果在圣物位置，拾取
                    if unit.pos.x == relic_pos["x"] and unit.pos.y == relic_pos["y"]:
                        if state.public["relic"]["cooldown"] == 0:
                            actions.append(GameAction(type="PICKUP", unitId=unit.id))
                        else:
                            actions.append(GameAction(type="WAIT", unitId=unit.id))
                    else:
                        # 朝圣物移动
                        dx = 1 if relic_pos["x"] > unit.pos.x else -1 if relic_pos["x"] < unit.pos.x else 0
                        dy = 1 if relic_pos["y"] > unit.pos.y else -1 if relic_pos["y"] < unit.pos.y else 0
                        
                        if dx != 0:
                            target_x = unit.pos.x + dx
                            target_y = unit.pos.y
                        elif dy != 0:
                            target_x = unit.pos.x
                            target_y = unit.pos.y + dy
                        else:
                            actions.append(GameAction(type="WAIT", unitId=unit.id))
                            continue
                        
                        actions.append(GameAction(
                            type="MOVE",
                            unitId=unit.id,
                            target={"x": target_x, "y": target_y}
                        ))
                else:
                    # Raider 或其他情况：待机
                    actions.append(GameAction(type="WAIT", unitId=unit.id))
        
        return actions
    
    def _log_decision(
        self, 
        state: GameStateResponse, 
        prompt: str, 
        response: Optional[str], 
        actions: List[GameAction],
        source: str
    ):
        """
        记录决策日志
        
        Args:
            state: 游戏状态
            prompt: 发送给 Codex 的 prompt
            response: Codex 的原始响应（可能为 None）
            actions: 最终生成的动作列表
            source: 决策来源（"codex" 或 "fallback"）
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = self.log_dir / f"turn_{state.turn:03d}_{timestamp}_{source}.json"
            
            log_data = {
                "timestamp": timestamp,
                "turn": state.turn,
                "side": state.self.side,
                "decision_source": source,
                "model": self.config.model if source == "codex" else None,
                "state_summary": {
                    "vp": state.self.vp,
                    "res": state.self.res,
                    "base_hp": state.self.base.hp,
                    "units": [
                        {
                            "id": u.id,
                            "type": u.type,
                            "hp": u.hp,
                            "pos": {"x": u.pos.x, "y": u.pos.y},
                            "carrying": u.carrying
                        }
                        for u in state.self.units
                    ]
                },
                "prompt": prompt if source == "codex" else None,
                "codex_response": response if source == "codex" else None,
                "actions": [action.model_dump() for action in actions]
            }
            
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, ensure_ascii=False, indent=2)
            
            logger.debug(f"决策日志已保存: {log_file}")
        
        except Exception as e:
            logger.warning(f"保存决策日志失败: {e}")

