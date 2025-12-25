"""
Codex AI 对战 GUI 启动器
一键创建对局、启动 Codex Bot，并实时查看决策活动
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import json
import time
import subprocess
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

# 检查依赖
try:
    import requests
except ImportError:
    print("错误: 缺少 requests 模块")
    print("请运行: pip install -r backend/requirements.txt")
    sys.exit(1)

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

try:
    from backend.codex_client.config import CodexConfig
    from backend.codex_client.decision_engine import CodexDecisionEngine
except ImportError as e:
    print(f"错误: 无法导入后端模块: {e}")
    print("请确保在项目根目录运行此脚本")
    sys.exit(1)


class CodexGUI:
    """Codex AI 对战 GUI"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Shadow Relay - Codex AI 对战控制台")
        self.root.geometry("1200x800")
        
        # 状态变量
        self.match_id: Optional[str] = None
        self.human_token: Optional[str] = None
        self.human_side: Optional[str] = None  # 人类阵营
        self.codex_side: str = "RED"
        self.codex_process: Optional[subprocess.Popen] = None
        self.base_url = "http://localhost:8000"
        
        # 日志监控
        self.log_monitor_running = False
        self.log_thread: Optional[threading.Thread] = None
        
        # 创建界面
        self._create_widgets()
        
        # 启动日志监控
        self._start_log_monitor()
    
    def _create_widgets(self):
        """创建 GUI 组件"""
        
        # 顶部控制面板
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)
        
        # 左侧：对局控制
        left_panel = ttk.LabelFrame(control_frame, text="对局控制", padding="10")
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        ttk.Label(left_panel, text="后端地址:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.base_url_var = tk.StringVar(value=self.base_url)
        ttk.Entry(left_panel, textvariable=self.base_url_var, width=30).grid(row=0, column=1, pady=5)
        
        ttk.Label(left_panel, text="AI 阵营:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.codex_side_var = tk.StringVar(value="RED")
        side_combo = ttk.Combobox(left_panel, textvariable=self.codex_side_var, 
                                 values=["RED", "BLUE"], state="readonly", width=27)
        side_combo.grid(row=1, column=1, pady=5)
        
        ttk.Button(left_panel, text="创建 AI 对局", 
                  command=self._create_match, width=25).grid(row=2, column=0, columnspan=2, pady=10)
        
        ttk.Button(left_panel, text="启动 Codex Bot", 
                  command=self._start_codex_bot, width=25).grid(row=3, column=0, columnspan=2, pady=5)
        
        ttk.Button(left_panel, text="停止 Codex Bot", 
                  command=self._stop_codex_bot, width=25).grid(row=4, column=0, columnspan=2, pady=5)
        
        # 右侧：对局信息
        right_panel = ttk.LabelFrame(control_frame, text="对局信息", padding="10")
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        ttk.Label(right_panel, text="对局 ID:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.match_id_var = tk.StringVar(value="未创建")
        ttk.Label(right_panel, textvariable=self.match_id_var, 
                 font=("Courier", 10, "bold"), foreground="blue").grid(row=0, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(right_panel, text="人类阵营:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.human_side_var = tk.StringVar(value="未创建")
        ttk.Label(right_panel, textvariable=self.human_side_var, 
                 font=("Courier", 10, "bold"), foreground="green").grid(row=1, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(right_panel, text="人类令牌:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.token_var = tk.StringVar(value="未创建")
        ttk.Label(right_panel, textvariable=self.token_var, 
                 font=("Courier", 10)).grid(row=2, column=1, sticky=tk.W, pady=5)
        
        ttk.Button(right_panel, text="复制加入信息", 
                  command=self._copy_join_info, width=20).grid(row=3, column=0, columnspan=2, pady=10)
        
        # 中间：日志显示区域
        log_frame = ttk.LabelFrame(self.root, text="Codex 活动日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 日志文本框（只读）
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20, wrap=tk.WORD,
                                                  font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 日志控制按钮
        log_control = ttk.Frame(log_frame)
        log_control.pack(fill=tk.X, pady=5)
        
        ttk.Button(log_control, text="清空日志", command=self._clear_log).pack(side=tk.LEFT, padx=5)
        ttk.Button(log_control, text="保存日志", command=self._save_log).pack(side=tk.LEFT, padx=5)
        
        # 底部：状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, 
                              relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _log(self, message: str, level: str = "INFO"):
        """添加日志到显示区域"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        tag = {
            "INFO": "",
            "SUCCESS": "success",
            "ERROR": "error",
            "WARNING": "warning"
        }.get(level, "")
        
        formatted_msg = f"[{timestamp}] [{level}] {message}\n"
        
        self.log_text.insert(tk.END, formatted_msg, tag)
        self.log_text.see(tk.END)
        
        # 配置标签颜色
        if tag == "success":
            self.log_text.tag_config("success", foreground="green")
        elif tag == "error":
            self.log_text.tag_config("error", foreground="red")
        elif tag == "warning":
            self.log_text.tag_config("warning", foreground="orange")
    
    def _clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)
        self._log("日志已清空")
    
    def _save_log(self):
        """保存日志到文件"""
        log_content = self.log_text.get(1.0, tk.END)
        if not log_content.strip():
            messagebox.showwarning("警告", "日志为空，无需保存")
            return
        
        filename = f"codex_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(log_content)
            messagebox.showinfo("成功", f"日志已保存到: {filename}")
            self._log(f"日志已保存到: {filename}", "SUCCESS")
        except Exception as e:
            messagebox.showerror("错误", f"保存日志失败: {e}")
            self._log(f"保存日志失败: {e}", "ERROR")
    
    def _copy_join_info(self):
        """复制加入信息到剪贴板"""
        if self.match_id and self.human_token and self.human_side:
            join_info = f"对局ID: {self.match_id}\n阵营: {self.human_side}\n令牌: {self.human_token}"
            self.root.clipboard_clear()
            self.root.clipboard_append(join_info)
            self._log(f"加入信息已复制到剪贴板:", "SUCCESS")
            self._log(f"  对局 ID: {self.match_id}")
            self._log(f"  人类阵营: {self.human_side}")
            self._log(f"  人类令牌: {self.human_token}")
            messagebox.showinfo("成功", 
                f"加入信息已复制到剪贴板！\n\n{join_info}\n\n"
                f"请在前端的 Live 模式中：\n"
                f"1. 输入对局 ID: {self.match_id}\n"
                f"2. 选择阵营: {self.human_side}\n"
                f"3. 输入令牌: {self.human_token}")
        else:
            messagebox.showwarning("警告", "尚未创建对局")
    
    def _create_match(self):
        """创建 AI 对局"""
        self.base_url = self.base_url_var.get().strip()
        self.codex_side = self.codex_side_var.get()
        
        self._log(f"正在创建 AI 对局（AI 阵营: {self.codex_side}）...")
        self.status_var.set("创建对局中...")
        
        try:
            url = f"{self.base_url}/match/create_with_codex"
            params = {
                "codex_side": self.codex_side,
                "auto_start": "false"  # 手动启动，方便控制
            }
            
            response = requests.post(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.match_id = data["match_id"]
                self.human_token = data["human_token"]
                self.human_side = data["human_side"]
                
                self.match_id_var.set(self.match_id)
                self.token_var.set(self.human_token)
                self.human_side_var.set(self.human_side)
                
                self._log(f"✓ 对局创建成功！", "SUCCESS")
                self._log(f"  对局 ID: {self.match_id}")
                self._log(f"  AI 阵营: {self.codex_side} ← Codex Bot 控制")
                self._log(f"  人类阵营: {self.human_side} ← 你需要加入这个阵营", "WARNING")
                self._log(f"  人类令牌: {self.human_token}")
                self._log(f"  种子: {data['seed']}")
                self.status_var.set(f"对局已创建: {self.match_id}")
                
                messagebox.showinfo("成功", 
                    f"对局创建成功！\n\n"
                    f"对局 ID: {self.match_id}\n"
                    f"AI 阵营: {self.codex_side}\n"
                    f"人类阵营: {self.human_side} ← 请选择此阵营\n"
                    f"人类令牌: {self.human_token}\n\n"
                    f"请在前端 Live 模式中加入对局。")
            else:
                error_msg = f"创建对局失败: HTTP {response.status_code}\n{response.text}"
                self._log(error_msg, "ERROR")
                messagebox.showerror("错误", error_msg)
                self.status_var.set("创建失败")
        
        except requests.exceptions.ConnectionError:
            error_msg = f"无法连接到后端: {self.base_url}\n请确保后端已启动！"
            self._log(error_msg, "ERROR")
            messagebox.showerror("连接错误", error_msg)
            self.status_var.set("连接失败")
        
        except Exception as e:
            error_msg = f"创建对局异常: {e}"
            self._log(error_msg, "ERROR")
            messagebox.showerror("错误", error_msg)
            self.status_var.set("创建失败")
    
    def _start_codex_bot(self):
        """启动 Codex Bot"""
        if not self.match_id:
            messagebox.showwarning("警告", "请先创建对局！")
            return
        
        if self.codex_process and self.codex_process.poll() is None:
            messagebox.showinfo("提示", "Codex Bot 已在运行中")
            return
        
        self._log(f"正在启动 Codex Bot（对局: {self.match_id}, 阵营: {self.codex_side}）...")
        self.status_var.set("启动 Codex Bot 中...")
        
        try:
            # 确定 token
            if self.codex_side == "RED":
                codex_token = f"red_{self.match_id}"
            else:
                codex_token = f"blue_{self.match_id}"
            
            # 构建命令
            cmd = [
                sys.executable,
                "-m", "backend.codex_client.cli",
                "--match-id", self.match_id,
                "--side", self.codex_side,
                "--token", codex_token,
                "--base-url", self.base_url,
                "--model", "gpt-5.2",
                "--verbose"
            ]
            
            # 启动子进程
            # 注意：在Windows上，需要设置环境变量确保UTF-8编码
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'
            env['PYTHONUTF8'] = '1'
            
            self.codex_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=False,  # 使用二进制模式，然后在监控线程中解码
                bufsize=1,
                env=env
            )
            
            # 启动监控线程
            monitor_thread = threading.Thread(
                target=self._monitor_codex_output,
                daemon=True
            )
            monitor_thread.start()
            
            self._log(f"✓ Codex Bot 已启动（PID: {self.codex_process.pid}）", "SUCCESS")
            self.status_var.set(f"Codex Bot 运行中 (PID: {self.codex_process.pid})")
            
        except Exception as e:
            error_msg = f"启动 Codex Bot 失败: {e}"
            self._log(error_msg, "ERROR")
            messagebox.showerror("错误", error_msg)
            self.status_var.set("启动失败")
    
    def _stop_codex_bot(self):
        """停止 Codex Bot"""
        if not self.codex_process:
            messagebox.showinfo("提示", "Codex Bot 未运行")
            return
        
        if self.codex_process.poll() is not None:
            self._log("Codex Bot 已停止")
            self.codex_process = None
            return
        
        try:
            self._log("正在停止 Codex Bot...")
            self.codex_process.terminate()
            
            # 等待进程结束（最多 5 秒）
            try:
                self.codex_process.wait(timeout=5)
                self._log("✓ Codex Bot 已停止", "SUCCESS")
            except subprocess.TimeoutExpired:
                self.codex_process.kill()
                self.codex_process.wait()
                self._log("✓ Codex Bot 已强制终止", "WARNING")
            
            self.codex_process = None
            self.status_var.set("Codex Bot 已停止")
            
        except Exception as e:
            error_msg = f"停止 Codex Bot 失败: {e}"
            self._log(error_msg, "ERROR")
            messagebox.showerror("错误", error_msg)
    
    def _monitor_codex_output(self):
        """监控 Codex Bot 的输出"""
        if not self.codex_process:
            return
        
        try:
            import io
            # 由于 stdout 是二进制流（text=False），我们需要用 TextIOWrapper 解码
            text_stream = io.TextIOWrapper(
                self.codex_process.stdout,
                encoding='utf-8',
                errors='replace',  # 替换无法解码的字符
                line_buffering=True
            )
            
            for line in text_stream:
                if line:
                    # 清理可能的乱码字符和控制字符
                    cleaned_line = line.strip()
                    # 在主线程中更新 GUI
                    self.root.after(0, self._log, cleaned_line)
        except Exception as e:
            self.root.after(0, self._log, f"监控输出异常: {e}", "ERROR")
    
    def _start_log_monitor(self):
        """启动决策日志文件监控"""
        self.log_monitor_running = True
        self.log_thread = threading.Thread(target=self._monitor_decision_logs, daemon=True)
        self.log_thread.start()
    
    def _monitor_decision_logs(self):
        """监控决策日志文件"""
        log_dir = Path("logs/codex_decisions")
        log_dir.mkdir(parents=True, exist_ok=True)
        
        last_files = set()
        
        while self.log_monitor_running:
            try:
                # 获取所有日志文件
                current_files = set(log_dir.glob("turn_*.json"))
                
                # 找出新文件
                new_files = current_files - last_files
                
                for log_file in sorted(new_files, key=lambda p: p.stat().st_mtime):
                    try:
                        with open(log_file, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        
                        # 在主线程中显示决策信息
                        self.root.after(0, self._display_decision, data)
                        
                    except Exception as e:
                        pass  # 忽略读取错误
                
                last_files = current_files
                
                time.sleep(1)  # 每秒检查一次
            
            except Exception:
                pass  # 忽略监控错误
    
    def _display_decision(self, data: dict):
        """显示决策详情"""
        turn = data.get("turn", "?")
        source = data.get("decision_source", "unknown")
        model = data.get("model", "unknown")
        
        self._log(f"\n{'='*60}", "INFO")
        self._log(f"回合 {turn} 决策 ({source})", "SUCCESS")
        
        if source == "codex":
            self._log(f"  模型: {model}")
            
            # 显示状态摘要
            state = data.get("state_summary", {})
            if state:
                self._log(f"  状态: VP={state.get('vp', 0)}, "
                         f"资源={state.get('res', 0)}, "
                         f"基地HP={state.get('base_hp', 0)}")
            
            # 显示动作
            actions = data.get("actions", [])
            if actions:
                self._log(f"  动作 ({len(actions)} 个):")
                for i, action in enumerate(actions, 1):
                    action_str = json.dumps(action, ensure_ascii=False, indent=4)
                    self._log(f"    {i}. {action_str}")
            
            # 显示 Codex 响应（可选，可能很长）
            response = data.get("codex_response", "")
            if response and len(response) < 500:  # 只显示较短的响应
                self._log(f"  Codex 响应: {response[:200]}...")
        
        else:  # fallback
            self._log(f"  使用降级策略")
            actions = data.get("actions", [])
            if actions:
                for i, action in enumerate(actions, 1):
                    self._log(f"    {i}. {action.get('type', '?')} - 单位 {action.get('unitId', '?')}")
        
        self._log(f"{'='*60}\n", "INFO")
    
    def on_closing(self):
        """窗口关闭时的清理"""
        self.log_monitor_running = False
        
        if self.codex_process and self.codex_process.poll() is None:
            if messagebox.askyesno("确认", "Codex Bot 仍在运行，是否停止？"):
                self._stop_codex_bot()
        
        self.root.destroy()


def main():
    """主函数"""
    root = tk.Tk()
    app = CodexGUI(root)
    
    # 设置关闭事件
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # 显示欢迎信息
    app._log("="*60)
    app._log("Shadow Relay - Codex AI 对战控制台")
    app._log("="*60)
    app._log("使用说明:")
    app._log("1. 确保后端已启动 (python -m backend.app.main)")
    app._log("2. 点击 '创建 AI 对局' 创建新对局")
    app._log("3. 点击 '启动 Codex Bot' 启动 AI")
    app._log("4. 在前端使用对局 ID 和令牌加入游戏")
    app._log("5. 实时查看 Codex 的决策活动")
    app._log("="*60)
    app._log("")
    
    root.mainloop()


if __name__ == "__main__":
    main()

