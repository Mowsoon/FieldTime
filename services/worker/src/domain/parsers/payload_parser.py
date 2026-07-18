import re
from typing import Tuple, Optional


class PayloadParser:
    """A class to parse payloads from the timesheet"""

    PROJECT_CODE_REGEX = re.compile(r"(P\d{5}(?:-[A-Za-z]{2})?)")

    @classmethod
    def extract_project_and_pm(cls, raw_project_string: Optional[str]) -> Tuple[str, str]:

        if not raw_project_string:
            return "", ""

        project_code = ""
        pm_name = ""

        parts = str(raw_project_string).split("\n", 1)

        if len(parts) > 1:
            pm_name = parts[1].strip()

        match = cls.PROJECT_CODE_REGEX.search(parts[0])
        if match:
            project_code = match.group(1).upper()
        else:
            project_code = parts[0].strip()

        return project_code, pm_name
