"""MySQL DB 연결 및 데이터 저장.

C 코드의 db_func.c (lMysqlConnect, SEND_DB, connect_fiqDB, connect_hankyungDB)를 대체한다.
"""

import logging
from datetime import datetime

import pymysql

from src.config_loader import load_ini
from src.models import ServerStatus


def _connect(section: str, logger: logging.Logger):
    """config/database.ini 의 지정 섹션으로 MySQL 연결을 생성."""
    cfg = load_ini("database.ini")

    host = cfg.get(section, "ipaddr", fallback="")
    user = cfg.get(section, "userid", fallback="")
    passwd = cfg.get(section, "passwd", fallback="")
    dbname = cfg.get(section, "dbname", fallback="")
    port = cfg.getint(section, "portno", fallback=3306)

    if not all([host, user, passwd, dbname]):
        logger.error("DB 설정을 읽을 수 없습니다: [%s]", section)
        return None

    try:
        conn = pymysql.connect(
            host=host, port=port, user=user, password=passwd,
            database=dbname, charset="utf8",
            autocommit=True,
        )
        with conn.cursor() as cur:
            cur.execute("SET character SET utf8")
            cur.execute("SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED")
        logger.info("[%s] DB CONNECT OK", section)
        return conn
    except pymysql.MySQLError as e:
        logger.error("[%s] DB Connect Error: [%d] %s", section, e.args[0], e.args[1])
        return None


def connect_fiq_db(logger: logging.Logger):
    """C 코드의 connect_fiqDB() 대응."""
    return _connect("SYSTEMCHECK", logger)


def connect_hankyung_db(logger: logging.Logger):
    """C 코드의 connect_hankyungDB() 대응."""
    return _connect("hankyung_dev", logger)


def save_report(results: dict, logger: logging.Logger):
    """REPORTING_CHECK_HK 테이블에 점검 결과를 INSERT.

    C 코드의 SEND_DB() 함수 대응.
    """
    conn = connect_fiq_db(logger)
    if not conn:
        return

    today = datetime.now().strftime("%Y%m%d")
    date_val = int(today)

    dev: ServerStatus = results["DEV"]
    back: ServerStatus = results["BACK"]
    real: ServerStatus = results["REAL"]

    query = """
        INSERT INTO REPORTING_CHECK_HK SET
            DATE      = %s,
            DEV_DISK  = %s, DEV_FEP  = %s, DEV_BPS  = %s, DEV_LOG  = %s, DEV_ERR  = %s,
            BACK_DISK = %s, BACK_FEP = %s, BACK_BPS = %s, BACK_LOG = %s, BACK_ERR = %s,
            REAL_DISK = %s, REAL_FEP = %s, REAL_BPS = %s, REAL_LOG = %s, REAL_ERR = %s
    """
    params = (
        date_val,
        dev.disk, dev.fep, dev.bps, dev.log, dev.err,
        back.disk, back.fep, back.bps, back.log, back.err,
        real.disk, real.fep, real.bps, real.log, real.err,
    )

    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
        logger.info("DB INSERT 완료: REPORTING_CHECK_HK (DATE=%d)", date_val)
    except pymysql.MySQLError as e:
        logger.error("DB INSERT 오류: [%d] %s", e.args[0], e.args[1])
    finally:
        conn.close()
