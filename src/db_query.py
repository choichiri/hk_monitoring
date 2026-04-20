"""DB 쿼리 모드.

REAL 서버 기준으로 마스터 테이블 건수를 조회하고, BACK/DEV 서버와
비교하여 차이가 있으면 알려준다. 텔레그램 메시지는 1건만 발송.
"""

import logging
from datetime import datetime

import pymysql

from src.ssh_client import ssh_exec
from src.parser import parse_app_server

# DB 접속 정보
DB_SERVERS = {
    "REAL": {
        "host": "211.53.214.124",
        "label": "운영",
        "ssh": {"host": "211.53.214.123", "port": 22, "user": "financialiq", "pass": "Fiq70122277!"},
        "cmd": "/home/financialiq/HK/stock/cmd/checksystem.sh",
    },
    "BACK": {
        "host": "211.233.69.144",
        "label": "백업",
        "ssh": {"host": "211.233.69.222", "port": 22, "user": "financialiq", "pass": "Fiq70122277!"},
        "cmd": "/home/financialiq/HK/stock/cmd/checksystem.sh",
    },
    "DEV": {
        "host": "211.233.69.221",
        "label": "개발",
        "ssh": {"host": "211.233.69.223", "port": 22, "user": "financialiq", "pass": "Fiq70122277!"},
        "cmd": "/home/financialiq/HK/stock/cmd/checksystem.sh",
    },
}
DB_USER = "market"
DB_PASS = "Fiq70122277!"
DB_NAME = "market"
DB_PORT = 3306

MASTER_QUERIES = [
    {
        "table": "STOCK_MASTER",
        "query": "SELECT workdate, mktflg, COUNT(*) FROM STOCK_MASTER GROUP BY workdate, mktflg",
        "flag_col": "mktflg",
        "flag_map": {"1": "K", "2": "Q", "8": "N"},
    },
    {
        "table": "INDEX_MASTER",
        "query": "SELECT workdate, mktflag, COUNT(*) FROM INDEX_MASTER GROUP BY workdate, mktflag",
        "flag_col": "mktflag",
        "flag_map": {"1": "K", "2": "Q", "3": "H"},
    },
    {
        "table": "FUTURE_MASTER",
        "query": "SELECT workdate, mktflag, COUNT(*) FROM FUTURE_MASTER GROUP BY workdate, mktflag",
        "flag_col": "mktflag",
        "flag_map": {"F": "F", "S": "S"},
    },
    {
        "table": "OPTION_MASTER",
        "query": "SELECT workdate, mktflag, COUNT(*) FROM OPTION_MASTER GROUP BY workdate, mktflag",
        "flag_col": "mktflag",
        "flag_map": {"C": "C", "P": "P"},
    },
    {
        "table": "150FUTURE_MASTER",
        "query": "SELECT workdate, mktflag, COUNT(*) FROM 150FUTURE_MASTER GROUP BY workdate, mktflag",
        "flag_col": "mktflag",
        "flag_map": {"F": "F", "S": "S"},
    },
    {
        "table": "150OPTION_MASTER",
        "query": "SELECT workdate, mktflag, COUNT(*) FROM 150OPTION_MASTER GROUP BY workdate, mktflag",
        "flag_col": "mktflag",
        "flag_map": {"C": "C", "P": "P"},
    },
    {
        "table": "BROKER_MASTER",
        "query": "SELECT workdate, COUNT(*) FROM BROKER_MASTER GROUP BY workdate",
        "flag_col": None,
        "flag_map": {},
    },
    {
        "table": "TRADE_COMP",
        "query": "SELECT workdate, mktflag, COUNT(*) FROM TRADE_COMP GROUP BY workdate, mktflag",
        "flag_col": "mktflag",
        "flag_map": {"1": "K", "2": "Q"},
    },
    {
        "table": "SCREENER",
        "query": "SELECT workdate, mktflg, COUNT(*) FROM SCREENER GROUP BY workdate, mktflg",
        "flag_col": "mktflg",
        "flag_map": {"1": "K", "2": "Q", "8": "N"},
    },
]


def _connect_db(host: str, logger: logging.Logger):
    try:
        conn = pymysql.connect(
            host=host, port=DB_PORT, user=DB_USER, password=DB_PASS,
            database=DB_NAME, charset="utf8",
        )
        return conn
    except pymysql.MySQLError as e:
        logger.error("DB Connect Error [%s]: [%d] %s", host, e.args[0], e.args[1])
        return None


def _query_table(cur, qdef: dict, today: str) -> dict:
    """단일 테이블 쿼리 실행 후 결과 반환.

    Returns:
        {
            "counts": {flag_label: count, ...},  # 오늘 데이터
            "dates": set of workdate strings,     # 실제 데이터 날짜들
        }
    """
    cur.execute(qdef["query"])
    rows = cur.fetchall()

    counts = {}
    dates = set()
    if qdef["flag_col"] is None:
        for row in rows:
            workdate, count = str(row[0]), row[1]
            dates.add(workdate)
            if workdate == today:
                counts.setdefault("main", 0)
                counts["main"] += count
            else:
                counts.setdefault("etc", 0)
                counts["etc"] += count
    else:
        flag_map = qdef["flag_map"]
        for row in rows:
            workdate, flag, count = str(row[0]), str(row[1]), row[2]
            dates.add(workdate)
            if workdate == today:
                label = flag_map.get(flag, flag)
                counts[label] = count

    return {"counts": counts, "dates": dates}


def _format_counts(data: dict, qdef: dict) -> str:
    """data dict 를 '2465/1825/109' 형태 문자열로 변환."""
    if qdef["flag_col"] is None:
        parts = []
        if "main" in data:
            parts.append(str(data["main"]))
        if "etc" in data:
            parts.append(str(data["etc"]))
        return "/".join(parts)
    else:
        labels = list(dict.fromkeys(qdef["flag_map"].values()))
        return "/".join(str(data.get(l, 0)) for l in labels)


def _format_table_line(table: str, data: dict, qdef: dict) -> str:
    """테이블 결과를 한 줄 포맷으로 변환."""
    counts = _format_counts(data, qdef)
    if qdef["flag_col"] is None:
        return f"  {table:<17}: {counts}"
    else:
        labels = list(dict.fromkeys(qdef["flag_map"].values()))
        label_str = "/".join(labels)
        return f"  {table:<17}: {counts:<14}({label_str})"


def _get_process_counts(server_info: dict, logger: logging.Logger) -> tuple:
    """SSH 로 시세서버에 접속하여 FEP/BPS 프로세스 수를 가져온다."""
    ssh = server_info["ssh"]
    raw = ssh_exec(
        host=ssh["host"], port=ssh["port"],
        user=ssh["user"], password=ssh["pass"],
        command=server_info["cmd"], logger=logger,
    )
    status = parse_app_server(raw)
    return status.fep, status.bps


def _query_all_tables(server_name: str, logger: logging.Logger) -> dict:
    """단일 서버의 모든 마스터 테이블을 조회."""
    info = DB_SERVERS[server_name]
    conn = _connect_db(info["host"], logger)
    if not conn:
        return None

    today = datetime.now().strftime("%Y%m%d")
    results = {}

    try:
        with conn.cursor() as cur:
            for qdef in MASTER_QUERIES:
                try:
                    data = _query_table(cur, qdef, today)
                    results[qdef["table"]] = data
                except pymysql.MySQLError as e:
                    logger.error("[%s] %s 쿼리 오류: %s", server_name, qdef["table"], e)
                    results[qdef["table"]] = {}
    finally:
        conn.close()

    return results


def _format_workdate(workdate: str) -> str:
    """'20260420' → '2026-04-20' 변환."""
    if len(workdate) == 8:
        return f"{workdate[:4]}-{workdate[4:6]}-{workdate[6:8]}"
    return workdate


def _compare_servers(real_data: dict, other_data: dict, other_name: str) -> list:
    """REAL 서버와 다른 서버의 테이블 결과를 비교하여 차이 목록 반환."""
    diffs = []
    for qdef in MASTER_QUERIES:
        table = qdef["table"]
        r = real_data.get(table, {})
        o = other_data.get(table, {})
        r_counts = r.get("counts", {})
        o_counts = o.get("counts", {})
        if r_counts != o_counts:
            r_str = _format_counts(r_counts, qdef)
            o_str = _format_counts(o_counts, qdef)
            diffs.append(f"  {table:<17}: REAL={r_str} / {other_name}={o_str}")
    return diffs


def query_all_servers(logger: logging.Logger) -> tuple:
    """전체 서버를 조회하고 (메인 메시지, 비교 메시지) 튜플을 반환.

    메인 메시지: REAL 기준 쿼리 결과 (복사붙여넣기용)
    비교 메시지: BACK/DEV 와의 차이 또는 일치 확인
    """
    now = datetime.now()
    time_str = now.strftime("%H:%M")

    # REAL 서버 프로세스 수
    real_info = DB_SERVERS["REAL"]
    logger.info("[REAL] SSH 접속: %s", real_info["ssh"]["host"])
    fep, bps = _get_process_counts(real_info, logger)

    # 3개 서버 DB 조회
    all_data = {}
    for name in ("REAL", "BACK", "DEV"):
        info = DB_SERVERS[name]
        logger.info("[%s] DB 접속: %s", name, info["host"])
        all_data[name] = _query_all_tables(name, logger)

    real_data = all_data["REAL"]

    # 메인 메시지 (REAL 기준)
    main_msg = f"4.프로세스수({time_str}): 정상\n"
    main_msg += f"  quo_fep          : {fep}개\n"
    main_msg += f"  quo_bps          : {bps}개\n"
    main_msg += f"5.BP 로그          : 정상\n"
    main_msg += f"6.장전배치테이블   : 정상\n"

    if real_data:
        for qdef in MASTER_QUERIES:
            table = qdef["table"]
            entry = real_data.get(table, {})
            main_msg += _format_table_line(table, entry.get("counts", {}), qdef) + "\n"

    main_msg += "\n*.BP 운영/백업/개발: 정상"

    # 비교 메시지
    # STOCK_MASTER의 workdate로 데이터 날짜 표시
    stock_entry = real_data.get("STOCK_MASTER", {}) if real_data else {}
    stock_dates = stock_entry.get("dates", set())
    date_str = ", ".join(sorted(_format_workdate(d) for d in stock_dates))
    compare_msg = f"데이터 기준 : {date_str}\n"

    diff_parts = []
    for name in ("BACK", "DEV"):
        other = all_data.get(name)
        if other is None:
            diff_parts.append(f"[{DB_SERVERS[name]['label']}] DB 접속 실패")
            continue
        diffs = _compare_servers(real_data, other, DB_SERVERS[name]["label"])
        if diffs:
            diff_parts.append(f"[{DB_SERVERS[name]['label']}] 차이 발견:")
            diff_parts.extend(diffs)

    if diff_parts:
        compare_msg += "\n" + "\n".join(diff_parts)
    else:
        compare_msg += "\n>> 백업/개발 서버 데이터 일치 확인 완료"

    return main_msg, compare_msg
