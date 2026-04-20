"""설정 파일 로더.

C 코드의 lib_profile_str / lGetProStr 호환 설정 파일 파서 및
INI 기반 설정 로더를 제공한다.
"""

import os
import re
import configparser
from pathlib import Path

# 프로젝트 루트: src/ 의 상위
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
LOG_DIR = PROJECT_ROOT / "logs"


def _get_config_path(filename: str) -> Path:
    return CONFIG_DIR / filename


def load_ini(filename: str) -> configparser.ConfigParser:
    """config/ 디렉토리에서 INI 파일을 로드."""
    cp = configparser.ConfigParser()
    path = _get_config_path(filename)
    cp.read(str(path), encoding="utf-8")
    return cp


def read_cfg_legacy(filepath: str, section: str, key: str) -> str:
    """C 코드의 lGetProStr 호환 파서.

    기존 설정 파일 형식(공백/= 혼용)을 그대로 읽는다.
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            in_section = False
            target_section = f"[{section}]"
            for line in f:
                line = line.strip()
                if not line or line[0] in ("#", ";"):
                    continue
                if line.startswith("["):
                    in_section = (line == target_section)
                    continue
                if in_section:
                    parts = re.split(r"[\s=\t]+", line, maxsplit=1)
                    if len(parts) == 2 and parts[0] == key:
                        return parts[1].strip()
    except FileNotFoundError:
        pass
    return ""
