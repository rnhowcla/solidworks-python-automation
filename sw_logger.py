"""SolidWorks 日志与诊断——结构化日志、COM 诊断、错误恢复。"""

import logging
import sys
import time
import gc
import ctypes
from pathlib import Path
from datetime import datetime
from typing import Optional, Callable
from contextlib import contextmanager

import pythoncom
import win32com.client

# === 日志设置 ===

_logger = logging.getLogger("sw_auto")
_logger.setLevel(logging.DEBUG)

_default_handler = None


def setup_logger(log_file: str = None, level: int = logging.INFO,
                 console: bool = True):
    """初始化日志系统。log_file=None 时只输出到控制台。"""
    global _default_handler, _logger

    _logger.handlers.clear()

    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(logging.Formatter(
            '[%(levelname).1s] %(asctime)s %(message)s',
            datefmt='%H:%M:%S'
        ))
        _logger.addHandler(console_handler)

    if log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        ))
        _logger.addHandler(file_handler)


def get_logger():
    return _logger


# === 计时器 ===


@contextmanager
def log_step(description: str):
    """带日志和计时的上下文管理器。"""
    _logger.info(f"START: {description}")
    t0 = time.perf_counter()
    try:
        yield
    except Exception as e:
        elapsed = time.perf_counter() - t0
        _logger.error(f"FAIL:  {description} ({elapsed:.2f}s) — {e}")
        raise
    else:
        elapsed = time.perf_counter() - t0
        _logger.info(f"DONE:  {description} ({elapsed:.2f}s)")


# === COM 诊断 ===


def get_sw_process_info():
    """获取 SolidWorks 进程信息（PID、GDI 对象数等）。"""
    try:
        import subprocess
        result = subprocess.run(
            ['tasklist', '/fi', 'IMAGENAME eq SLDWORKS.exe', '/fo', 'csv', '/nh'],
            capture_output=True, text=True, timeout=10
        )
        if result.stdout.strip():
            # 简单的 CSV 解析
            parts = result.stdout.strip().split('","')
            if len(parts) >= 6:
                return {
                    "name": parts[0].strip('"'),
                    "pid": int(parts[1].strip('"')),
                    "session": parts[2].strip('"'),
                    "memory_kb": parts[4].strip('"').replace(',', ''),
                }
        return None
    except Exception:
        return None


def get_gdi_count(pid: int = None) -> int:
    """获取进程的 GDI 对象数。接近 10,000 会崩溃。"""
    try:
        if pid is None:
            info = get_sw_process_info()
            if info:
                pid = info["pid"]
            else:
                return -1

        import subprocess
        result = subprocess.run(
            ['powershell', '-Command',
             f'(Get-Process -Id {pid}).GDIObjects'],
            capture_output=True, text=True, timeout=10
        )
        if result.stdout.strip():
            return int(result.stdout.strip())
        return -1
    except Exception:
        return -1


def check_gdi_health(pid: int = None, warn_at: int = 5000, critical_at: int = 8000):
    """检查 GDI 健康状态。"""
    count = get_gdi_count(pid)
    if count < 0:
        _logger.warning("无法获取 GDI 计数")
        return "unknown"
    if count > critical_at:
        _logger.critical(f"GDI 对象 {count} > {critical_at} — 即将崩溃，立即释放资源!")
        return "critical"
    if count > warn_at:
        _logger.warning(f"GDI 对象 {count} > {warn_at} — 注意资源泄漏")
        return "warning"
    _logger.debug(f"GDI 对象: {count} (OK)")
    return "ok"


def com_state_diagnostic():
    """打印 COM 状态诊断信息。"""
    info = {
        "pythoncom_loaded": pythoncom is not None,
        "dispatch_ok": False,
        "sw_running": False,
        "gdi_count": -1,
    }
    try:
        sw_app = win32com.client.GetActiveObject("SldWorks.Application")
        info["sw_running"] = True
    except Exception:
        pass
    try:
        sw_app = win32com.client.Dispatch("SldWorks.Application")
        info["dispatch_ok"] = True
        sw_app.Quit()
    except Exception:
        pass
    info["gdi_count"] = get_gdi_count()
    return info


# === 错误恢复 ===


def safe_call(func: Callable, *args, default=None, max_retries: int = 3, **kwargs):
    """安全调用函数，返回 (result, error)。

    自动处理 RPC_E_SERVERCALL_RETRYLATER（SW 忙碌，HRESULT=-2147417846）。
    """
    RPC_RETRY = -2147417846
    last_error = None
    for attempt in range(max_retries):
        try:
            result = func(*args, **kwargs)
            return result, None
        except pythoncom.com_error as e:
            last_error = e
            if e.args[0] == RPC_RETRY and attempt < max_retries - 1:
                _logger.debug(f"SW 忙碌，重试 {attempt + 1}/{max_retries}")
                time.sleep(1.0)
            else:
                _logger.error(f"COM 错误: {e}")
                break
        except Exception as e:
            last_error = e
            _logger.warning(f"尝试 {attempt + 1}/{max_retries} 失败: {e}")
            if attempt < max_retries - 1:
                time.sleep(1.0)
                gc.collect()
    _logger.error(f"所有 {max_retries} 次尝试均失败: {last_error}")
    return default, last_error


def force_quit_sw():
    """强制关闭所有 SolidWorks 进程（最后手段）。"""
    import subprocess
    try:
        subprocess.run(['taskkill', '/f', '/im', 'SLDWORKS.exe'],
                       capture_output=True, timeout=30)
        _logger.info("已强制关闭 SolidWorks 进程")
        return True
    except Exception as e:
        _logger.error(f"强制关闭失败: {e}")
        return False


# === 会话跟踪 ===


class SessionTracker:
    """跟踪自动化会话的关键指标。"""

    def __init__(self):
        self.start_time = time.perf_counter()
        self.docs_opened = 0
        self.docs_closed = 0
        self.features_created = 0
        self.exports_done = 0
        self.errors = 0

    def elapsed(self) -> float:
        return time.perf_counter() - self.start_time

    def summary(self) -> dict:
        return {
            "elapsed_sec": self.elapsed(),
            "docs_opened": self.docs_opened,
            "docs_closed": self.docs_closed,
            "features_created": self.features_created,
            "exports_done": self.exports_done,
            "errors": self.errors,
            "docs_leaked": self.docs_opened - self.docs_closed,
        }

    def log_summary(self):
        s = self.summary()
        _logger.info(
            f"会话摘要: {s['elapsed_sec']:.1f}s | "
            f"文档 {s['docs_opened']}开/{s['docs_closed']}关({s['docs_leaked']}泄漏) | "
            f"特征 {s['features_created']} | "
            f"导出 {s['exports_done']} | "
            f"错误 {s['errors']}"
        )
        if s['docs_leaked'] > 0:
            _logger.warning(f"⚠ {s['docs_leaked']} 个文档未关闭")


# 全局会话追踪器
_session = SessionTracker()


def get_session():
    return _session
