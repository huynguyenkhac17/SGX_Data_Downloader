# Recovery Manager Module

import json
import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List
import time

from ..core.downloader import SGXDownloader
from ..utils.date_utils import format_date_for_sgx, parse_sgx_date


class RecoveryManager:
    """
    Manage failed download recovery
    """

    def __init__(self, config: dict):
        self.config = config
        self.recovery_config = config['recovery']
        self.recovery_file = Path("data/recovery/failed_downloads.json")
        self.max_retry_attempts = self.recovery_config.get('max_retry_attempts', 5)
        self.retry_interval_hours = self.recovery_config.get('retry_interval_hours', 2)
        self.cleanup_days = self.recovery_config.get('cleanup_days', 30)
        self.logger = logging.getLogger(__name__)

        # Ensure recovery directory exists
        self.recovery_file.parent.mkdir(parents=True, exist_ok=True)
        self.failed_downloads = self._load_failed_downloads()

    def log_failed_download(self, target_date: date, file_type: str, 
                          error: str, url: str = None):
        """Ghi nhận một file download bị lỗi"""
        date_str = format_date_for_sgx(target_date)
        failure_key = f"{date_str}_{file_type}"

        failure_record = {
            'date': date_str,
            'file_type': file_type,
            'error': error,
            'url': url,
            'first_failed': datetime.now().isoformat(),
            'last_attempt': datetime.now().isoformat(),
            'attempt_count': 1,
            'status': 'failed'
        }

        if failure_key in self.failed_downloads:
            existing = self.failed_downloads[failure_key]
            failure_record['first_failed'] = existing['first_failed']
            failure_record['attempt_count'] = existing.get('attempt_count', 0) + 1

        self.failed_downloads[failure_key] = failure_record
        self._save_failed_downloads()
        self.logger.warning(f"Logged failed download: {file_type} for date {target_date}")

    def retry_failed_downloads(self) -> int:
        """Retry all failed downloads"""
        if not self.failed_downloads:
            self.logger.info("No files to retry")
            return 0

        ready_for_retry = self._get_ready_for_retry()
        if not ready_for_retry:
            self.logger.info("No files are ready for retry")
            return 0

        downloader = SGXDownloader(self.config)
        success_count = 0

        for failure_key, failure_record in ready_for_retry.items():
            try:
                target_date = parse_sgx_date(failure_record['date'])
                file_type = failure_record['file_type']

                date_folder = downloader.download_path / failure_record['date']
                date_folder.mkdir(parents=True, exist_ok=True)

                success = downloader._download_file_type(target_date, file_type, date_folder)

                if success:
                    del self.failed_downloads[failure_key]
                    success_count += 1
                else:
                    self.failed_downloads[failure_key]['last_attempt'] = datetime.now().isoformat()
                    self.failed_downloads[failure_key]['attempt_count'] += 1

            except Exception as e:
                self.logger.error(f"Error when retrying {failure_key}: {e}")

            time.sleep(1)

        self._save_failed_downloads()
        self.logger.info(f"Retry completed: {success_count} successful")
        return success_count

    def _get_ready_for_retry(self) -> Dict[str, dict]:
        """
        Get list of files ready for retry
        """
        ready_files = {}
        current_time = datetime.now()

        for failure_key, failure_record in self.failed_downloads.items():
            if failure_record.get('status') == 'abandoned':
                continue

            if failure_record.get('attempt_count', 0) >= self.max_retry_attempts:
                continue

            last_attempt = datetime.fromisoformat(failure_record['last_attempt'])
            time_since_last = current_time - last_attempt

            if time_since_last >= timedelta(hours=self.retry_interval_hours):
                ready_files[failure_key] = failure_record

        return ready_files

    def _load_failed_downloads(self) -> Dict[str, dict]:
        """
        Load failed downloads từ file
        """
        if not self.recovery_file.exists():
            return {}

        try:
            with open(self.recovery_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Error loading failed downloads: {e}")
            return {}

    def _save_failed_downloads(self):
        """
        Save failed downloads to file
        """
        try:
            with open(self.recovery_file, 'w') as f:
                json.dump(self.failed_downloads, f, indent=2, sort_keys=True)
        except Exception as e:
            self.logger.error(f"Error saving failed downloads: {e}")
