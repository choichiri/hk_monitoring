"""서버 점검 실행.

C 코드의 CHECK_DEV_HK, CHECK_BACK_HK, ... 함수들을 통합한다.
"""

import logging

from src.config_loader import load_ini
from src.ssh_client import ssh_exec
from src.parser import parse_app_server, parse_db_server
from src.models import ServerStatus, DBServerStatus

APP_SERVERS = ("DEV", "BACK", "REAL")
DB_SERVERS = ("DEV_DB", "BACK_DB", "REAL_DB")


def _load_server_config() -> dict:
    """config/servers.ini 에서 서버 접속 정보를 로드."""
    cfg = load_ini("servers.ini")
    servers = {}
    for section in cfg.sections():
        servers[section] = {
            "host": cfg.get(section, "host"),
            "port": cfg.getint(section, "port"),
            "user": cfg.get(section, "user"),
            "pass": cfg.get(section, "pass"),
            "cmd":  cfg.get(section, "cmd"),
        }
    return servers


def check_all_servers(logger: logging.Logger) -> dict:
    """모든 서버를 점검하고 결과를 dict 로 반환.

    Returns:
        {
            "DEV": ServerStatus, "BACK": ServerStatus, "REAL": ServerStatus,
            "DEV_DB": DBServerStatus, "BACK_DB": DBServerStatus, "REAL_DB": DBServerStatus,
        }
    """
    servers = _load_server_config()
    results = {}

    # 시세 서버
    for name in APP_SERVERS:
        info = servers.get(name)
        if not info:
            logger.error("서버 설정 없음: %s", name)
            results[name] = ServerStatus()
            continue

        logger.info("HANKYUNG_%s SERVER CONNECT", name)
        raw = ssh_exec(
            host=info["host"], port=info["port"],
            user=info["user"], password=info["pass"],
            command=info["cmd"], logger=logger,
        )
        status = parse_app_server(raw)
        results[name] = status
        logger.info(
            "[%s] DISK=%s, FEP=%d, BPS=%d, LOG=%d, ERR=%d, KDQ=%d, KSP=%d, ETF=%d",
            name, status.disk, status.fep, status.bps, status.log, status.err,
            status.kdq, status.ksp, status.etf,
        )

    # DB 서버
    for name in DB_SERVERS:
        info = servers.get(name)
        if not info:
            logger.error("서버 설정 없음: %s", name)
            results[name] = DBServerStatus()
            continue

        logger.info("HANKYUNG_%s SERVER CONNECT", name)
        raw = ssh_exec(
            host=info["host"], port=info["port"],
            user=info["user"], password=info["pass"],
            command=info["cmd"], logger=logger,
        )
        status = parse_db_server(raw)
        results[name] = status
        logger.info("[%s] DISK=%s", name, status.disk)

    return results
