"""运维辅助：检查主机网络连通性。"""

from __future__ import annotations

import subprocess


def ping_host(host: str) -> int:
    """检查给定主机的连通性，返回 ping 命令退出码。"""
    result = subprocess.run(
        f"ping -n 1 {host}",
        shell=True,
        capture_output=True,
        check=False,
        text=True,
    )
    return result.returncode
