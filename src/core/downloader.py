# SGX Downloader Core Module


import requests
import logging
import time
import os
from pathlib import Path
from datetime import date, timedelta
from typing import List, Optional, Tuple
from urllib.parse import urljoin

from ..data.index_manager import IndexManager
from ..utils.date_utils import is_business_day, get_business_days
from ..utils.file_utils import ensure_directory, validate_file_size


class SGXDownloader:
    """
    Main downloader class for SGX derivatives data
    """

    FILE_TYPES = [
        "WEBPXTICK_DT",
        "TickData_structure.dat", 
        "TC",
        "TC_structure.dat"
    ]

    def __init__(self, config: dict):
        self.config = config
        self.sgx_config = config['sgx']
        self.files_config = config['files']

        self.base_url = self.sgx_config['base_url']
        self.max_retries = self.sgx_config.get('max_retries', 3)
        self.retry_delay = self.sgx_config.get('retry_delay', 5)
        self.timeout = self.sgx_config.get('timeout', 30)
        self.chunk_size = self.sgx_config.get('chunk_size', 8192)

        self.download_path = Path(self.files_config['download_path'])
        ensure_directory(self.download_path)

        # Initialize session with proper headers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'SGX-Downloader/1.0 (Python)',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        })

        self.index_manager = IndexManager(config)
        self.logger = logging.getLogger(__name__)

    def download_daily_files(self, target_date: date) -> dict:
        """
        Tải tất cả file cho specific date
        """
        if not is_business_day(target_date):
            self.logger.warning(f"{target_date} non-business day. Cancelled.")
            return {}

        self.logger.info(f"Starting download for {target_date}")

        results = {}
        date_folder = self.download_path / target_date.strftime('%Y-%m-%d')
        ensure_directory(date_folder)

        for file_type in self.FILE_TYPES:
            try:
                success = self._download_file_type(target_date, file_type, date_folder)
                results[file_type] = success

                if success:
                    self.logger.info(f"Download successful: {file_type}")
                else:
                    self.logger.error(f"Download failed: {file_type}")

            except Exception as e:
                self.logger.error(f"Error downloading {file_type}: {e}")
                results[file_type] = False

        success_count = sum(1 for v in results.values() if v)
        self.logger.info(f"Results: {success_count}/{len(self.FILE_TYPES)} file successfully downloaded for {target_date}")

        return results

    def download_date_range(self, start_date: date, end_date: date) -> dict:
        """
        Download files for a range of dates
        """
        business_days = get_business_days(start_date, end_date)
        self.logger.info(f"Downloading files for {len(business_days)} business days")

        all_results = {}

        for business_date in business_days:
            self.logger.info(f"Processing date {business_date}")
            results = self.download_daily_files(business_date)
            all_results[business_date] = results

            # Small delay between dates to be respectful
            time.sleep(1)

        return all_results

    def _download_file_type(self, target_date: date, file_type: str, 
                           output_folder: Path) -> bool:
        """
        Donwnload specific file type file
        """
        try:
            # Build URL for the file
            url = self._build_file_url(target_date, file_type)
            if not url:
                self.logger.warning(f"Cannot build URL for {file_type} on {target_date}")
                return False

            # Determine output filename
            filename = self._get_filename(target_date, file_type)
            output_path = output_folder / filename

            # Skip if file already exists and is valid
            if output_path.exists() and validate_file_size(output_path):
                self.logger.info(f"File đã tồn tại: {filename}")
                return True

            return self._download_with_retry(url, output_path)

        except Exception as e:
            self.logger.error(f"Error downloading {file_type}: {e}")
            return False

    def _build_file_url(self, target_date: date, file_type: str) -> Optional[str]:
        """
        Build URL to download file
        """
        try:
            url_id = self.index_manager.get_url_id(target_date)
            if not url_id:
                return None

            if file_type in ["TickData_structure.dat", "TC_structure.dat"]:
                # File cấu trúc không có định dạng ngày trong tên
                filename = file_type
            elif file_type == "WEBPXTICK_DT":
                filename = f"WEBPXTICK_DT-{target_date.strftime('%Y%m%d')}.zip"
            elif file_type == "TC":
                filename = f"TC_{target_date.strftime('%Y%m%d')}.txt"
            else:
                return None

            url = f"{self.base_url}/{url_id}/{filename}"
            return url

        except Exception as e:
            self.logger.error(f"Lỗi tạo URL: {e}")
            return None

    def _get_filename(self, target_date: date, file_type: str) -> str:
        """
        Create file name to save locally
        """
        if file_type in ["TickData_structure.dat", "TC_structure.dat"]:
            return file_type
        elif file_type == "WEBPXTICK_DT":
            return f"WEBPXTICK_DT-{target_date.strftime('%Y%m%d')}.zip"
        elif file_type == "TC":
            return f"TC_{target_date.strftime('%Y%m%d')}.txt"
        else:
            return f"{file_type}_{target_date.strftime('%Y%m%d')}"

    def _download_with_retry(self, url: str, output_path: Path) -> bool:
        """
        Download file with retry mechanism
        """
        for attempt in range(1, self.max_retries + 1):
            try:
                self.logger.debug(f"Trying to download file {attempt}: {url}")
                response = self.session.get(
                    url, 
                    stream=True, 
                    timeout=self.timeout
                )
                response.raise_for_status()

                # Download with chunks
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=self.chunk_size):
                        if chunk:
                            f.write(chunk)

                # Validate downloaded file
                if validate_file_size(output_path):
                    self.logger.debug(f"Downloaded successfully: {output_path.name}")
                    return True
                else:
                    self.logger.warning(f"Downloaded file has issues: {output_path.name}")
                    output_path.unlink(missing_ok=True)

            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Attempt {attempt} failed: {e}")
                if output_path.exists():
                    output_path.unlink(missing_ok=True)

            except Exception as e:
                self.logger.error(f"Error at attempt {attempt}: {e}")
                if output_path.exists():
                    output_path.unlink(missing_ok=True)

            # Wait before retry (except last attempt)
            if attempt < self.max_retries:
                sleep_time = self.retry_delay * (2 ** (attempt - 1))  # Exponential backoff
                self.logger.info(f"Waiting {sleep_time}s before retrying...")
                time.sleep(sleep_time)

        self.logger.error(f"Failed after {self.max_retries} attempts: {url}")
        return False
