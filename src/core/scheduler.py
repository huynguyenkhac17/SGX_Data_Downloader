# Scheduler Module


import schedule
import time
import logging
from datetime import datetime, date
import pytz
import signal

from ..core.downloader import SGXDownloader
from ..core.recovery import RecoveryManager
from ..utils.date_utils import get_last_business_day, is_business_day


class SGXScheduler:
    """
    Schedule daily SGX data downloads
    """

    def __init__(self, config: dict):
        self.config = config
        self.schedule_config = config['schedule']
        self.daily_time = self.schedule_config['daily_time']
        self.timezone_str = self.schedule_config.get('timezone', 'Asia/Singapore')

        self.downloader = SGXDownloader(config)
        self.recovery_manager = RecoveryManager(config)
        self.logger = logging.getLogger(__name__)
        self.running = False

        try:
            self.timezone = pytz.timezone(self.timezone_str)
        except Exception as e:
            self.logger.error(f"Invalid timezone {self.timezone_str}: {e}")
            self.timezone = pytz.UTC

    def start_daemon(self):
        """
        Start scheduler daemon
        """
        self.logger.info(f"Starting SGX Scheduler daemon")
        self.logger.info(f"Schedule: {self.daily_time} ({self.timezone_str})")

        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        schedule.every().day.at(self.daily_time).do(self._daily_job)
        schedule.every(4).hours.do(self._recovery_job)
        schedule.every().day.at("00:00").do(self._cleanup_job)

        self.running = True
        self._initial_check()

        try:
            while self.running:
                schedule.run_pending()
                time.sleep(60)
        except KeyboardInterrupt:
            self.logger.info("Received KeyboardInterrupt, shutting down...")
        finally:
            self._shutdown()

    def _daily_job(self):
        """
        Daily download job
        """
        try:
            current_time = datetime.now(self.timezone)
            self.logger.info(f"Starting daily job at {current_time}")

            target_date = get_last_business_day(date.today())
            self.logger.info(f"Downloading data for date: {target_date}")

            results = self.downloader.download_daily_files(target_date)

            for file_type, success in results.items():
                if not success:
                    self.recovery_manager.log_failed_download(
                        target_date, file_type, "Failed during daily job", None
                    )

            success_count = sum(1 for v in results.values() if v)
            total_files = len(results)
            self.logger.info(f"Daily job completed: {success_count}/{total_files} successful")

        except Exception as e:
            self.logger.error(f"Error in daily job: {e}", exc_info=True)

    def _recovery_job(self):
        """
        Recovery job
        """
        try:
            self.logger.info("Starting recovery job")
            success_count = self.recovery_manager.retry_failed_downloads()

            if success_count > 0:
                self.logger.info(f"Recovery job: {success_count} file restored successfully")
            else:
                self.logger.debug("ℹRecovery job: No files to recover")

        except Exception as e:
            self.logger.error(f"Error in recovery job: {e}", exc_info=True)

    def _cleanup_job(self):
        """
        Cleanup job
        """
        try:
            self.logger.info("Starting cleanup job")
            cleaned_count = self.recovery_manager.cleanup_old_failures()
            self.logger.info(f"Cleanup job completed: {cleaned_count} old records deleted")
        except Exception as e:
            self.logger.error(f"Error in cleanup job: {e}", exc_info=True)
    def _initial_check(self):
        """
        Initial check when starting daemon
        """
        try:
            yesterday = get_last_business_day()
            if is_business_day(yesterday):
                date_folder = self.downloader.download_path / yesterday.strftime('%Y-%m-%d')

                if not date_folder.exists():
                    self.logger.info(f"Missing data for {yesterday}, downloading...")
                    results = self.downloader.download_daily_files(yesterday)

            success_count = self.recovery_manager.retry_failed_downloads()
            if success_count > 0:
                self.logger.info(f"Successfully restored {success_count} files on initial check")

        except Exception as e:
            self.logger.error(f"Error in initial check: {e}", exc_info=True)

    def _signal_handler(self, signum, frame):
        """
        Handle shutdown signal
        """
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.running = False

    def _shutdown(self):
        """Shutdown gracefully"""
        self.logger.info("Shutting down scheduler...")
        schedule.clear()
        self.logger.info("Scheduler has shutdown")