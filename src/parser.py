"""checksystem.sh 출력 파서.

checksystem.sh 출력 형식:
    Filesystem               Size  Used Avail Use% Mounted on
    /dev/mapper/centos-root   91G   43G   49G  47% /
    +------------------------------------------------------------------------------+
    | PROCESS COUNT CHK                                                            |
    +------------------------------------------------------------------------------*
    FEP=12*
    BPS=24*
    LOG=37*
    ERR=1420*
    KDQ=181585177*
    KSP=168906174*
    ETF=151082453*
    ADJCOUNT=0*
"""

import re

from src.models import ServerStatus, DBServerStatus


def _parse_key_values(raw: str) -> dict:
    """KEY=VALUE* 형식의 라인들을 dict 로 파싱."""
    result = {}
    for m in re.finditer(r"^([A-Z]+)=(\d+)\*", raw, re.MULTILINE):
        result[m.group(1)] = int(m.group(2))
    return result


def _parse_disk_avail(raw: str) -> str:
    """df 출력에서 Avail 컬럼 값을 추출.

    예: '/dev/mapper/centos-root   91G   43G   49G  47% /' → '49G'
    """
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("/dev") or line.startswith("tmpfs"):
            parts = line.split()
            # df 컬럼: Filesystem  Size  Used  Avail  Use%  Mounted
            #          [0]         [1]   [2]   [3]    [4]   [5]
            if len(parts) >= 5:
                return parts[3]
    return "0"


def parse_app_server(raw: str) -> ServerStatus:
    """시세서버(DEV/BACK/REAL) checksystem.sh 출력 파싱."""
    status = ServerStatus()
    status.disk = _parse_disk_avail(raw)

    kv = _parse_key_values(raw)
    status.fep = kv.get("FEP", 0)
    status.bps = kv.get("BPS", 0)
    status.log = kv.get("LOG", 0)
    status.err = kv.get("ERR", 0)
    status.kdq = kv.get("KDQ", 0)
    status.ksp = kv.get("KSP", 0)
    status.etf = kv.get("ETF", 0)

    return status


def parse_db_server(raw: str) -> DBServerStatus:
    """DB서버(DEV_DB/BACK_DB/REAL_DB) checksystem.sh 출력 파싱."""
    status = DBServerStatus()
    status.disk = _parse_disk_avail(raw)
    return status
