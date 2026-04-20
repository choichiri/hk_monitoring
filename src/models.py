"""데이터 모델.

C 코드의 전역 변수(D_DISK, D_FEP, ... DB_DISK_D 등)를 dataclass로 구조화.
"""

from dataclasses import dataclass


@dataclass
class ServerStatus:
    """시세서버(DEV/BACK/REAL) 점검 결과."""
    disk: str = "0"
    fep: int = 0
    bps: int = 0
    log: int = 0
    err: int = 0
    kdq: int = 0
    ksp: int = 0
    etf: int = 0


@dataclass
class DBServerStatus:
    """DB서버(DEV_DB/BACK_DB/REAL_DB) 점검 결과."""
    disk: str = "0"
