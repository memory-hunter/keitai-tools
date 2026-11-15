import logging
import sys

LEVEL_COLORS = {
    logging.DEBUG: '\033[36m',
    logging.INFO: '\033[32m',
    logging.WARNING: '\033[33m',
    logging.ERROR: '\033[31m',
    logging.CRITICAL: '\033[1;31m',
}
LEVEL_ICONS = {
    logging.DEBUG: '[D]',
    logging.INFO: '[I]',
    logging.WARNING: '[W]',
    logging.ERROR: '[E]',
    logging.CRITICAL: '[C]',
}
RESET = '\033[0m'


class ColoredFormatter(logging.Formatter):
    def format(self, record):
        color = LEVEL_COLORS.get(record.levelno, RESET)
        icon = LEVEL_ICONS.get(record.levelno, '')
        return f"{color}{icon} {record.getMessage()}{RESET}"


class PlainFormatter(logging.Formatter):
    def format(self, record):
        icon = LEVEL_ICONS.get(record.levelno, '')
        return f"{icon} {record.getMessage()}"


def setup_logging(verbose=False):
    level = logging.DEBUG if verbose else logging.INFO
    handler = logging.StreamHandler(sys.stdout)
    if sys.stdout.isatty():
        handler.setFormatter(ColoredFormatter())
    else:
        handler.setFormatter(PlainFormatter())
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(handler)
