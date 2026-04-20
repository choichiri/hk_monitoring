"""텔레그램 발송 메시지 생성.

C 코드 main() 함수의 sprintf/strcat 메시지 조립 로직을 재현한다.
"""

from datetime import datetime

from src.models import ServerStatus, DBServerStatus


def build_messages(results: dict) -> tuple:
    """점검 결과로부터 (메인 메시지, KDQ/KSP/ETF 메시지) 튜플을 생성.

    Args:
        results: check_all_servers() 반환값

    Returns:
        (main_msg, kdq_msg)
    """
    today = datetime.now().strftime("%Y%m%d")

    dev: ServerStatus = results["DEV"]
    back: ServerStatus = results["BACK"]
    real: ServerStatus = results["REAL"]
    db_dev: DBServerStatus = results["DEV_DB"]
    db_back: DBServerStatus = results["BACK_DB"]
    db_real: DBServerStatus = results["REAL_DB"]

    msg = f"[{today}][06:55] 서버시스템 리포팅\n"

    # 1. 파일시스템 Avail
    msg += (
        f"1.파일시스템(Avail) : 정상\n"
        f"  시세서버 : 운영:{real.disk} 백업:{back.disk} 개발:{dev.disk}\n"
        f"  DB서버   : 운영:{db_real.disk} 백업:{db_back.disk} 개발:{db_dev.disk}\n"
    )

    # 2. FEP 점검 (프로세스 12개가 아니면 에러)
    if dev.fep != 12 or back.fep != 12 or real.fep != 12:
        msg += (
            f"2.FEP/BP FileQ      : 에러\n"
            f"3.FEP 로그         : 에러\n\n"
            f"*.FEP운영/백업/개발 : 에러\n"
            f"ERROR: FEP 실행이 되지 않음"
            f"({real.fep:02d}/{back.fep:02d}/{dev.fep:02d})\n"
        )
        for label, s in [("HK DEV", dev), ("HK_BACK", back), ("HK_REAL", real)]:
            msg += (
                f"==================[{label}]===================\n"
                f"DISK=[{s.disk}]\n"
                f"FEP  =[{s.fep:02d}]\n"
                f"BPS  =[{s.bps:02d}]\n"
                f"LOG  =[{s.log:02d}]\n"
                f"ERR  =[{s.err:02d}]\n"
            )
    else:
        msg += (
            "2.FEP/BP FileQ      : 정상\n"
            "3.FEP 로그          : 정상\n\n"
            "*.FEP운영/백업/개발 : 정상\n"
        )

    # KDQ/KSP/ETF 메시지
    kdq_msg = (
        f"***** KDQ/KSP/ETF  데이터 수신 확인 *****\n"
        f"[DEVL] {dev.kdq}/{dev.ksp}/{dev.etf}\n"
        f"[BACK] {back.kdq}/{back.ksp}/{back.etf}\n"
        f"[REAL] {real.kdq}/{real.ksp}/{real.etf}\n"
    )

    return msg, kdq_msg
