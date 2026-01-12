# Index Manager Module


import json
import logging
import requests
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, List
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import time

from ..utils.date_utils import get_business_days, format_date_for_sgx, parse_sgx_date


class IndexManager:
    """
    Manage URL ID mapping for SGX dates
    """

    def __init__(self, config: dict):
        self.config = config
        self.index_config = config['index']
        self.sgx_config = config['sgx']

        self.index_file = Path(self.index_config['file_path'])
        self.start_date = datetime.strptime(self.index_config['start_date'], '%Y-%m-%d').date()
        self.start_url_id = self.index_config['start_url_id']
        self.base_url = self.sgx_config['base_url']

        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()

        # Ensure index directory exists
        self.index_file.parent.mkdir(parents=True, exist_ok=True)

        # Load existing index
        self.index_data = self._load_index()

    def get_url_id(self, target_date: date) -> Optional[int]:
        """
        Get URL ID for a specific date
        """
        date_str = format_date_for_sgx(target_date)

        # Check in existing index first
        if date_str in self.index_data:
            return self.index_data[date_str]

        # Try to calculate based on business days from start date
        calculated_id = self._calculate_url_id(target_date)
        if calculated_id:
            # Verify by trying to access the URL
            if self._verify_url_id(target_date, calculated_id):
                self.index_data[date_str] = calculated_id
                self._save_index()
                return calculated_id

        # Last resort: crawl SGX website to find the mapping
        crawled_id = self._crawl_url_id(target_date)
        if crawled_id:
            self.index_data[date_str] = crawled_id
            self._save_index()
            return crawled_id

        self.logger.warning(f"URL not found for {target_date}")
        return None

    def _calculate_url_id(self, target_date: date) -> Optional[int]:
        """
        Calculate URL ID based on number of business days from start date
        """
        try:
            if target_date < self.start_date:
                return None

            business_days = get_business_days(self.start_date, target_date)
            days_count = len(business_days) - 1  # Exclude start date

            estimated_id = self.start_url_id + days_count
            return estimated_id

        except Exception as e:
            self.logger.error(f"Cal {target_date}: {e}")
            return None

    def _verify_url_id(self, target_date: date, url_id: int) -> bool:
        """
        Verify URL ID is correct with optimized timeout
        """
        try:
            # Try to access the URL header with shorter timeout
            test_url = f"{self.base_url}/{url_id}/TickData_structure.dat"

            response = self.session.head(test_url, timeout=5)
            return response.status_code == 200

        except requests.Timeout:
            # Timeout might mean server is slow, but URL might be valid
            # Try with GET request for small file size check
            try:
                test_url = f"{self.base_url}/{url_id}/TC_structure.dat"
                response = self.session.head(test_url, timeout=3)
                return response.status_code == 200
            except Exception:
                return False
        except Exception:
            return False

    def _crawl_url_id(self, target_date: date) -> Optional[int]:
        """
        Crawl SGX website to find URL ID for the target date
        """
        try:
            # Assume SGX has a page listing dates and corresponding URL IDs
            self.logger.warning(f"Crawling not implemented for date {target_date}")
            return None

        except Exception as e:
            self.logger.error(f"Error crawling URL ID for {target_date}: {e}")
            return None

    def update_index(self) -> int:
        """
        Update index table
        """
        self.logger.info("Starting to update index table...")

        # Get the latest date in the index
        latest_date = self._get_latest_indexed_date()
        if not latest_date:
            latest_date = self.start_date

        # Update today
        today = date.today()
        business_days = get_business_days(latest_date, today)

        new_entries = 0
        for business_date in business_days:
            date_str = format_date_for_sgx(business_date)

            if date_str not in self.index_data:
                url_id = self._calculate_url_id(business_date)
                if url_id and self._verify_url_id(business_date, url_id):
                    self.index_data[date_str] = url_id
                    new_entries += 1
                    self.logger.debug(f"Added index: {date_str} -> {url_id}")

        if new_entries > 0:
            self._save_index()
            self.logger.info(f"Updated {new_entries} new entries into index")
        else:
            self.logger.info("No new entries to update")

        return new_entries

    def rebuild_index(self) -> int:
        """
        Rebuild index table with progress bar and parallel verification
        """
        self.logger.info("Starting to rebuild index table...")
        start_time = time.time()

        self.index_data = {}

        # Rebuild from start date to today
        today = date.today()
        business_days = get_business_days(self.start_date, today)

        created_entries = 0
        failed_entries = 0
        
        # Use ThreadPoolExecutor for parallel verification
        with ThreadPoolExecutor(max_workers=5) as executor:
            # Submit all tasks
            futures = {}
            for i, business_date in enumerate(business_days):
                url_id = self.start_url_id + i
                future = executor.submit(self._verify_url_id, business_date, url_id)
                futures[future] = (i, business_date, url_id)
            
            # Process completed tasks with progress bar
            with tqdm(total=len(business_days), desc="Rebuilding index", unit="day") as pbar:
                for future in as_completed(futures):
                    i, business_date, url_id = futures[future]
                    date_str = format_date_for_sgx(business_date)
                    
                    try:
                        is_valid = future.result()
                        if is_valid:
                            self.index_data[date_str] = url_id
                            created_entries += 1
                        else:
                            failed_entries += 1
                    except Exception as e:
                        self.logger.debug(f"Error verifying {business_date}: {e}")
                        failed_entries += 1
                    
                    pbar.update(1)
        
        self._save_index()
        elapsed_time = time.time() - start_time
        
        self.logger.info(f"Rebuilt index with {created_entries} entries in {elapsed_time:.1f}s")
        if failed_entries > 0:
            self.logger.info(f"Skipped {failed_entries} invalid entries")
        
        return created_entries

    def rebuild_index_fast(self) -> int:
        """
        Fast rebuild index without URL verification (much faster!)
        """
        self.logger.info("Starting fast rebuild index...")
        start_time = time.time()

        self.index_data = {}

        # Rebuild from start date to today
        today = date.today()
        business_days = get_business_days(self.start_date, today)

        # Fast rebuild: just calculate URL IDs without verification
        with tqdm(total=len(business_days), desc="Fast rebuilding index", unit="day") as pbar:
            for i, business_date in enumerate(business_days):
                date_str = format_date_for_sgx(business_date)
                url_id = self.start_url_id + i
                
                # Skip verification for speed
                self.index_data[date_str] = url_id
                pbar.update(1)
        
        self._save_index()
        elapsed_time = time.time() - start_time
        
        self.logger.info(f"Fast rebuilt index with {len(self.index_data)} entries in {elapsed_time:.1f}s")
        
        return len(self.index_data)

    def _load_index(self) -> Dict[str, int]:
        """
        Load index data from file
        """
        if not self.index_file.exists():
            self.logger.info("Index file does not exist, creating new one")
            return {}

        try:
            with open(self.index_file, 'r') as f:
                data = json.load(f)

            self.logger.info(f"Loaded {len(data)} entries from index file")
            return data

        except Exception as e:
            self.logger.error(f"Error loading index file: {e}")
            return {}

    def _save_index(self):
        """
        Save index data to file
        """
        try:
            with open(self.index_file, 'w') as f:
                json.dump(self.index_data, f, indent=2, sort_keys=True)

            self.logger.debug(f"Saved index with {len(self.index_data)} entries")

        except Exception as e:
            self.logger.error(f"Error saving index file: {e}")

    def _get_latest_indexed_date(self) -> Optional[date]:
        """
        Get the latest date in the index
        """
        if not self.index_data:
            return None

        try:
            latest_date_str = max(self.index_data.keys())
            return parse_sgx_date(latest_date_str)
        except Exception as e:
            self.logger.error(f"Error finding latest date in index: {e}")
            return None

    def get_index_stats(self) -> dict:
        """
        Get statistics about the index table
        """
        if not self.index_data:
            return {'total_entries': 0}

        dates = [parse_sgx_date(date_str) for date_str in self.index_data.keys()]

        return {
            'total_entries': len(self.index_data),
            'earliest_date': min(dates) if dates else None,
            'latest_date': max(dates) if dates else None,
            'file_size': self.index_file.stat().st_size if self.index_file.exists() else 0
        }
