"""
测试 Codex CLI 集成
用于验证 Codex CLI 调用是否正常工作
"""
import subprocess
import sys
import json
import tempfile
import io

# Windows 环境下设置 UTF-8 输出
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


def test_codex_command_exists():
    """测试 Codex CLI 命令是否可用"""
    print("1. 测试 Codex CLI 命令...")
    
    use_shell = __import__("os").name == 'nt'
    try:
        result = subprocess.run(
            ["codex", "--help"],
            capture_output=True,
            text=True,
            timeout=5,
            shell=use_shell
        )
        
        if result.returncode == 0:
            print("   ✓ Codex CLI 命令可用")
            return True
        else:
            print(f"   ✗ Codex CLI 返回错误: {result.stderr}")
            return False
    
    except FileNotFoundError:
        print("   ✗ 未找到 'codex' 命令")
        print("   提示：请确保 Codex CLI 已安装并添加到 PATH")
        return False
    except subprocess.TimeoutExpired:
        print("   ✗ Codex CLI 命令超时")
        return False
    except Exception as e:
        print(f"   ✗ 测试失败: {e}")
        return False


def test_codex_simple_call():
    """测试简单的 Codex CLI 调用"""
    print("\n2. 测试 Codex CLI 调用...")
    
    # 简单的测试 prompt
    test_prompt = """请返回一个 JSON 数组，包含以下动作：
单位 1 移动到 (5, 5)
单位 2 待机

输出格式（仅返回 JSON，不要任何解释）：
[
  {"type": "MOVE", "unitId": "1", "target": {"x": 5, "y": 5}},
  {"type": "WAIT", "unitId": "2"}
]
"""
    
    try:
        use_shell = __import__("os").name == 'nt'
        # 调用 Codex CLI（使用 exec 子命令进行非交互调用）
        result = subprocess.run(
            [
                "codex", "exec",
                "-m", "gpt-5.2",
                "-c", "max_tokens=500",
                "-c", "temperature=0.3",
                "--dangerously-bypass-approvals-and-sandbox"
            ],
            input=test_prompt,
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8',
            shell=use_shell
        )
        
        if result.returncode == 0:
            response = result.stdout.strip()
            print(f"   ✓ Codex CLI 调用成功")
            print(f"   响应: {response[:100]}...")
            
            # 尝试解析 JSON
            try:
                data = json.loads(response)
                print(f"   ✓ JSON 解析成功，包含 {len(data)} 个动作")
                return True
            except json.JSONDecodeError:
                print(f"   ⚠ JSON 解析失败，但调用成功")
                return True
        else:
            print(f"   ✗ Codex CLI 返回错误: {result.stderr}")
            return False
    
    except subprocess.TimeoutExpired:
        print("   ✗ Codex CLI 超时（30秒）")
        return False
    except Exception as e:
        print(f"   ✗ 测试失败: {e}")
        return False


def test_config_loading():
    """测试配置加载"""
    print("\n3. 测试配置加载...")
    
    try:
        from backend.codex_client.config import CodexConfig
        
        config = CodexConfig()
        print(f"   ✓ 配置加载成功")
        print(f"   - 模型: {config.model} (可通过环境变量 CODEX_MODEL 修改)")
        print(f"   - 超时: {config.timeout}s")
        print(f"   - 最大 tokens: {config.max_tokens}")
        print(f"   - 温度: {config.temperature}")
        return True
    
    except Exception as e:
        print(f"   ✗ 配置加载失败: {e}")
        return False


def test_decision_engine_init():
    """测试决策引擎初始化"""
    print("\n4. 测试决策引擎初始化...")
    
    try:
        from backend.codex_client.decision_engine import CodexDecisionEngine
        
        engine = CodexDecisionEngine()
        print(f"   ✓ 决策引擎初始化成功")
        print(f"   - 规则文档加载: {'✓' if engine.game_rules else '✗'}")
        print(f"   - Schema 加载: {'✓' if engine.action_schema else '✗'}")
        print(f"   - 示例加载: {len(engine.examples)} 个")
        return True
    
    except Exception as e:
        print(f"   ✗ 决策引擎初始化失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("="*60)
    print("Codex CLI 集成测试")
    print("="*60)
    
    results = []
    
    # 运行测试
    results.append(("Codex 命令可用性", test_codex_command_exists()))
    
    if results[0][1]:  # 如果 Codex 命令可用，继续测试
        results.append(("Codex 简单调用", test_codex_simple_call()))
    else:
        print("\n⚠ 跳过 Codex 调用测试（命令不可用）")
    
    results.append(("配置加载", test_config_loading()))
    results.append(("决策引擎初始化", test_decision_engine_init()))
    
    # 总结
    print("\n" + "="*60)
    print("测试结果总结")
    print("="*60)
    
    for name, passed in results:
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"{name}: {status}")
    
    passed_count = sum(1 for _, p in results if p)
    total_count = len(results)
    
    print(f"\n总计: {passed_count}/{total_count} 测试通过")
    
    if passed_count == total_count:
        print("\n🎉 所有测试通过！系统已就绪。")
        return 0
    else:
        print("\n⚠ 部分测试失败，请检查上述错误。")
        return 1


if __name__ == "__main__":
    sys.exit(main())

