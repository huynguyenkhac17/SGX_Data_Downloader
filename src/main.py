#!/usr/bin/env python3
# SGX Derivatives Data Downloader

import click
import sys
import os
from pathlib import Path
from datetime import datetime, date
import logging.config
import yaml

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from .config.config_loader import ConfigLoader
from .core.downloader import SGXDownloader
from .core.scheduler import SGXScheduler
from .core.recovery import RecoveryManager
from .utils.logger import setup_logging

@click.command()
@click.option('--config', '-c', type=str, help='YAML config file path', default=str(project_root / 'config' / 'default.yaml'))
@click.option('--date', '-d', 'target_date_str', type=str, help='Download for specific date (YYYY-MM-DD)')
@click.option('--start-date', type=str, help='Start date (YYYY-MM-DD)')
@click.option('--end-date', type=str, help='End date (YYYY-MM-DD)')
@click.option('--today', is_flag=True, help='Download today\'s files')
@click.option('--daemon', is_flag=True, help='Run in daemon mode (daily)')
@click.option('--retry-failed', is_flag=True, help='Retry failed downloads')
@click.option('--rebuild-index', is_flag=True, help='Rebuild index table')
@click.option('--fast-rebuild', is_flag=True, help='Fast rebuild index (skip verification)')
@click.option('--verbose', '-v', is_flag=True, help='Display detailed logs')
def main(config, target_date_str, start_date, end_date, today, daemon, retry_failed, rebuild_index, fast_rebuild, verbose):
    """
    SGX Derivatives Data Downloader
    """
    try:
        # Load configuration
        config_loader = ConfigLoader(config)
        app_config = config_loader.load()

        # Setup logging
        setup_logging(app_config, verbose)
        logger = logging.getLogger(__name__)

        logger.info("Starting SGX Downloader")

        # Initialize components
        downloader = SGXDownloader(app_config)
        recovery_manager = RecoveryManager(app_config)

        # Handle different modes
        if rebuild_index or fast_rebuild:
            logger.info("Rebuilding index table...")
            if fast_rebuild:
                logger.info("Using fast rebuild mode (skip verification)")
                downloader.index_manager.rebuild_index_fast()
            else:
                downloader.index_manager.rebuild_index()
            logger.info("Finished rebuilding index")
            return

        if retry_failed:
            logger.info("Retrying failed downloads...")
            success_count = recovery_manager.retry_failed_downloads()
            logger.info(f"Successfully retried {success_count} files")
            return

        if daemon:
            logger.info("Starting daemon mode...")
            scheduler = SGXScheduler(app_config)
            scheduler.start_daemon()
            return

        # Handle date-based downloads
        if today:
            target_date = date.today()
            logger.info(f"Downloading today's files: {target_date}")
            downloader.download_daily_files(target_date)

        elif target_date_str:
            target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date()
            logger.info(f"Downloading files for date: {target_date}")
            downloader.download_daily_files(target_date)

        elif start_date and end_date:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            logger.info(f"Downloading files from {start} to {end}")
            downloader.download_date_range(start, end)

        else:
            # Default: download today's files
            target_date = date.today()
            logger.info(f"Downloading default files (today): {target_date}")
            downloader.download_daily_files(target_date)

        logger.info("Finished downloading files")

    except Exception as e:
        logging.getLogger(__name__).error(f"Error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == '__main__':
    main()
