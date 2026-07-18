import datetime
from typing import Optional


class TimeRules:

    @staticmethod
    def is_hno(start: datetime.datetime, end: Optional[datetime.datetime] = None) -> bool:
        if start.weekday() >= 5 or (end and end.weekday() >= 5):
            return True

        if start.hour < 8 or start.hour >= 18:
            return True

        if end and (end.hour < 8 or end.hour >= 18):
            return True

        return False

    @staticmethod
    def is_am(dt: datetime.datetime) -> bool:
        return dt.hour < 13
