"""pytest 路径配置：确保项目根目录可被 import。

使测试能以 `from robot_application.xxx import ...` 访问核心包。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
