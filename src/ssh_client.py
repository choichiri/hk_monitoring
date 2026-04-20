"""SSH 원격 명령 실행.

C 코드의 checkdaily.sh (expect 기반 SSH)를 paramiko로 대체한다.
"""

import logging

import paramiko


def ssh_exec(
    host: str,
    port: int,
    user: str,
    password: str,
    command: str = "checksystem.sh",
    timeout: int = 10,
    logger: logging.Logger = None,
) -> str:
    """원격 서버에 SSH 접속 후 명령을 실행하고 stdout 을 반환."""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=host,
            port=port,
            username=user,
            password=password,
            timeout=timeout,
        )
        _, stdout, stderr = client.exec_command(command, timeout=timeout)
        output = stdout.read().decode("utf-8", errors="replace")
        err_output = stderr.read().decode("utf-8", errors="replace")
        if err_output and logger:
            logger.warning("SSH stderr [%s]: %s", host, err_output.strip())
        return output
    except Exception as e:
        if logger:
            logger.error("SSH connect failed [%s]: %s", host, e)
        return ""
    finally:
        client.close()
