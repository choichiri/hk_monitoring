#!/usr/bin/env python3
"""
SYSTEM_CHECK_HK - HK 서버 시스템 점검 리포팅

사용법:
    python main.py check    서버 시스템 점검 → 텔레그램 발송
    python main.py query    DB 마스터 테이블 조회 → 텔레그램 발송
"""

import sys

from src.logger import setup_logger
from src.telegram_bot import TelegramBot, load_telegram_config


def run_check(logger):
    """모드1: 서버 시스템 점검 → 텔레그램 발송."""
    from src.checker import check_all_servers
    from src.message_builder import build_messages

    token, chat_ids = load_telegram_config(logger)
    if not token:
        logger.error("텔레그램 설정 로드 실패, 종료합니다.")
        sys.exit(1)

    bot = TelegramBot(token)

    results = check_all_servers(logger)

    main_msg, kdq_msg = build_messages(results)
    print(main_msg)
    print(kdq_msg)

    for chat_id in chat_ids:
        ok1 = bot.send_message(chat_id, main_msg)
        logger.info("Telegram send [%d] main_msg: %s", chat_id, "OK" if ok1 else "FAIL")

        ok2 = bot.send_message(chat_id, kdq_msg)
        logger.info("Telegram send [%d] kdq_msg: %s", chat_id, "OK" if ok2 else "FAIL")


def run_query(logger):
    """모드2: DB 마스터 테이블 조회 → REAL 기준 메시지 1건 발송."""
    from src.db_query import query_all_servers

    token, chat_ids = load_telegram_config(logger)
    if not token:
        logger.error("텔레그램 설정 로드 실패, 종료합니다.")
        sys.exit(1)

    bot = TelegramBot(token)

    main_msg, compare_msg = query_all_servers(logger)
    print(main_msg)
    print()
    print(compare_msg)

    for chat_id in chat_ids:
        ok1 = bot.send_message(chat_id, main_msg)
        logger.info("Telegram send [%d] main_msg: %s", chat_id, "OK" if ok1 else "FAIL")

        ok2 = bot.send_message(chat_id, compare_msg)
        logger.info("Telegram send [%d] compare_msg: %s", chat_id, "OK" if ok2 else "FAIL")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "query"):
        print(__doc__.strip())
        sys.exit(1)

    mode = sys.argv[1]
    logger = setup_logger()
    logger.info("===== SYSTEM_CHECK_HK [%s] START =====", mode.upper())

    if mode == "check":
        run_check(logger)
    elif mode == "query":
        run_query(logger)

    logger.info("===== SYSTEM_CHECK_HK [%s] END =====", mode.upper())


if __name__ == "__main__":
    main()
