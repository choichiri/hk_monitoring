"""로깅 설정.

C 코드의 fiqDebug 함수를 Python logging 모듈로 대체한다.
로그 파일: logs/YYYYMMDD/SYSTEM_CHECK_HK_Debugging.YYYYMMDD
"""

import logging
from datetime import datetime

from src.config_loader import LOG_DIR

TARGET_NAME = "SYSTEM_CHECK_HK"


def setup_logger() -> logging.Logger:
    today = datetime.now().strftime("%Y%m%d")
    log_dir = LOG_DIR / today / TARGET_NAME
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / f"{TARGET_NAME}_Debugging.{today}"

    logger = logging.getLogger(TARGET_NAME)
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        fh = logging.FileHandler(str(log_file), encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fmt = logging.Formatter(
            "[%(asctime)s.%(msecs)03d] %(message)s",
            datefmt="%H:%M:%S",
        )
        fh.setFormatter(fmt)
        logger.addHandler(fh)

        sh = logging.StreamHandler()
        sh.setLevel(logging.INFO)
        sh.setFormatter(fmt)
        logger.addHandler(sh)

    return logger
