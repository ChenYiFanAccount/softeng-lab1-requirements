"""运维辅助：检查主机网络连通性。"""

from __future__ import annotations

import re
import subprocess

_HOST_PATTERN = re.compile(r"[A-Za-z0-9:][A-Za-z0-9.:-]{0,252}")


def ping_host(host: str) -> int:
    """检查给定主机的连通性，返回 ping 命令退出码。

    只接受 IP 地址或主机名形式的参数，并用参数列表调用 ping，
    不经过 shell，避免命令注入。
    """
    if not isinstance(host, str) or _HOST_PATTERN.fullmatch(host) is None:
        raise ValueError("host must be a valid IP address or hostname")
    result = subprocess.run(
        ["ping", "-n", "1", host],
        capture_output=True,
        check=False,
        text=True,
    )
    return result.returncode
