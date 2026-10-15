# -*- coding: utf-8 -*-
"""pytest 根配置：使项目根目录进入 sys.path，tests 可直接导入 robot_application。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
