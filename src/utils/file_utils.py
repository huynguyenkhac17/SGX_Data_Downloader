# File Utilities Module

import os
import hashlib
from pathlib import Path
from typing import Optional
import logging


def ensure_directory(directory_path: Path) -> None:
    """
    Ensure directory exists, create it if it doesn't
    """
    try:
        directory_path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        raise RuntimeError(f"Cannot create directory {directory_path}: {e}")


def validate_file_size(file_path: Path, min_size: int = 1) -> bool:
    """
    Check file size
    """
    try:
        if not file_path.exists():
            return False

        file_size = file_path.stat().st_size
        return file_size >= min_size

    except Exception:
        return False


def calculate_file_hash(file_path: Path, algorithm: str = 'sha256') -> Optional[str]:
    """
    Calculate hash of file
    """
    try:
        hash_obj = hashlib.new(algorithm)

        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                hash_obj.update(chunk)

        return hash_obj.hexdigest()

    except Exception as e:
        logging.getLogger(__name__).error(f"Cannot hash file {file_path}: {e}")
        return None


def cleanup_old_files(directory: Path, days_old: int) -> int:
    """
    Cleanup old files in directory
    """
    if not directory.exists():
        return 0

    logger = logging.getLogger(__name__)
    deleted_count = 0
    cutoff_time = datetime.now().timestamp() - (days_old * 24 * 3600)

    try:
        for file_path in directory.rglob('*'):
            if file_path.is_file():
                file_mtime = file_path.stat().st_mtime
                if file_mtime < cutoff_time:
                    file_path.unlink()
                    deleted_count += 1
                    logger.debug(f"Deleted old file: {file_path}")

    except Exception as e:
        logger.error(f"Error cleaning up old files: {e}")

    logger.info(f"Cleaned up {deleted_count} old files")
    return deleted_count


def get_file_info(file_path: Path) -> dict:
    """
    Get file infor
    """
    if not file_path.exists():
        return {'exists': False}

    try:
        stat_info = file_path.stat()

        return {
            'exists': True,
            'size': stat_info.st_size,
            'size_mb': round(stat_info.st_size / (1024 * 1024), 2),
            'created': datetime.fromtimestamp(stat_info.st_ctime),
            'modified': datetime.fromtimestamp(stat_info.st_mtime),
            'is_file': file_path.is_file(),
            'is_dir': file_path.is_dir(),
            'extension': file_path.suffix,
            'name': file_path.name
        }

    except Exception as e:
        logging.getLogger(__name__).error(f"Cannot get file info {file_path}: {e}")
        return {'exists': True, 'error': str(e)}


def safe_move_file(source: Path, destination: Path) -> bool:
    """
    Move file
    """
    try:
        # Ensure destination directory exists
        ensure_directory(destination.parent)

        # If destination exists, back it up
        if destination.exists():
            backup_path = destination.with_suffix(destination.suffix + '.backup')
            destination.rename(backup_path)

        source.rename(destination)
        return True

    except Exception as e:
        logging.getLogger(__name__).error(f"Cannot move file {source} -> {destination}: {e}")
        return False


from datetime import datetime
