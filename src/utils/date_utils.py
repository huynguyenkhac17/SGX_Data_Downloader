# Date Utilities Module


from datetime import date, datetime, timedelta
from typing import List
import holidays


def is_business_day(check_date: date) -> bool:
    """
    Check if a date is a business day
    """
    # Exclude weekends and holidays
    if check_date.weekday() >= 5:  # Saturday = 5, Sunday = 6
        return False

    # Singapore holidays
    sg_holidays = holidays.Singapore()
    return check_date not in sg_holidays


def get_business_days(start_date: date, end_date: date) -> List[date]:
    """
    Get a list of business days in a date range
    """
    if start_date > end_date:
        raise ValueError("start_date must be <= end_date")

    business_days = []
    current_date = start_date

    while current_date <= end_date:
        if is_business_day(current_date):
            business_days.append(current_date)
        current_date += timedelta(days=1)

    return business_days


def get_last_business_day(reference_date: date = None) -> date:
    """
    Get the last business day before or on the reference date
    """
    if reference_date is None:
        reference_date = date.today()

    check_date = reference_date
    while not is_business_day(check_date):
        check_date -= timedelta(days=1)

    return check_date


def format_date_for_sgx(target_date: date) -> str:
    """
    Format date for SGX (YYYYMMDD)
    """
    return target_date.strftime('%Y%m%d')


def parse_sgx_date(date_str: str) -> date:
    """
    Parse date from SGX format (YYYYMMDD)
    """
    return datetime.strptime(date_str, '%Y%m%d').date()


def get_singapore_time() -> datetime:
    """
    Get current time in Singapore timezone
    """
    import pytz
    sg_tz = pytz.timezone('Asia/Singapore')
    return datetime.now(sg_tz)


def is_sgx_market_hours(check_time: datetime = None) -> bool:
    """
    Check if it's SGX market hours
    """
    if check_time is None:
        check_time = get_singapore_time()

    # Get only the time part
    time_only = check_time.time()

    # Day: 8:30 AM - 12:00 PM
    if time_only >= datetime.strptime('08:30', '%H:%M').time():
        return True

    # Night : 12:00 AM - 5:15 AM  
    if time_only <= datetime.strptime('05:15', '%H:%M').time():
        return True

    return False
