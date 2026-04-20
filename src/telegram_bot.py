"""텔레그램 봇 메시지 발송.

C 코드의 telebot 라이브러리(telebot_send_message)를 requests 로 대체한다.
"""

import logging

import requests

from src.config_loader import load_ini


class TelegramBot:

    def __init__(self, token: str):
        self.token = token
        self.api_url = f"https://api.telegram.org/bot{token}"

    def send_message(self, chat_id: int, text: str, parse_mode: str = "HTML") -> bool:
        try:
            resp = requests.post(
                f"{self.api_url}/sendMessage",
                data={"chat_id": chat_id, "text": text, "parse_mode": parse_mode},
                timeout=10,
            )
            return resp.status_code == 200
        except requests.RequestException:
            return False


def load_telegram_config(logger: logging.Logger):
    """config/telegram.ini 에서 TOKEN / Chat ID 목록을 로드.

    Returns:
        (token: str, chat_ids: list[int])
    """
    cfg = load_ini("telegram.ini")

    token = cfg.get("SYSTEMCHK", "TOKEN", fallback="")
    if not token:
        logger.error("텔레그램 TOKEN을 읽을 수 없습니다")
        return None, []

    id_cnt = cfg.getint("SYSTEMCHK", "ID_CNT", fallback=0)

    chat_ids = []
    for i in range(1, id_cnt + 1):
        val = cfg.get("SYSTEMCHK", f"ID_{i}", fallback="")
        if val:
            chat_ids.append(int(val))
            logger.debug("[%d] ID_%d -> ChatID[%s]", i, i, val)

    return token, chat_ids
