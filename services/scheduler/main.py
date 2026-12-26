
import argparse
import logging
import os
import subprocess
import sys
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PIPELINE_STEPS = [
    "services.collector.main",
    "services.processor.main",
    "services.processor.map_filter",
]

UPDATE_INTERVAL_MINUTES = 30

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger("suomi-news-scheduler")


def run_pipeline():
    """Execute the news pipeline sequentially."""

    logger.info("=" * 50)
    logger.info("SUOMI NEWS MAP - PIPELINE STARTED")
    logger.info("=" * 50)

    for step in PIPELINE_STEPS:
        logger.info("Running: %s", step)

        subprocess.run(
            [sys.executable, "-m", step],
            cwd=PROJECT_ROOT,
            check=True,
        )

        logger.info("Completed: %s", step)

    logger.info("=" * 50)
    logger.info("NEWS PIPELINE COMPLETED SUCCESSFULLY")
    logger.info("=" * 50)

    # Signal that the first successful pipeline execution is complete.
    ready_file = os.getenv("PIPELINE_READY_FILE")

    if ready_file:
        Path(ready_file).touch()


def main():
    parser = argparse.ArgumentParser(
        description="Suomi News Map scheduler"
    )

    parser.add_argument(
        "--once",
        action="store_true",
        help="Run the pipeline once and exit.",
    )

    args = parser.parse_args()

    if args.once:
        run_pipeline()
        return

    # First execution must succeed before the scheduler becomes ready.
    run_pipeline()

    scheduler = BlockingScheduler(timezone="Europe/Helsinki")

    scheduler.add_job(
        run_pipeline,
        trigger="interval",
        minutes=UPDATE_INTERVAL_MINUTES,
        id="news_pipeline",
        max_instances=1,
        coalesce=True,
    )

    logger.info(
        "Scheduler started. Update interval: %s minutes.",
        UPDATE_INTERVAL_MINUTES,
    )

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    main()
