import logging
import os


def configure_logging() -> logging.Logger:
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    fastf1_level = logging.DEBUG if level <= logging.DEBUG else logging.WARNING
    logging.getLogger("fastf1").setLevel(fastf1_level)
    return logging.getLogger("f1_strategy")
