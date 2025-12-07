"""History management for conversions and repairs"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict
from dataclasses import dataclass, asdict
from enum import Enum


class JobType(Enum):
    """Type of job"""
    CONVERSION = "conversion"
    REPAIR = "repair"


class JobStatus(Enum):
    """Status of job"""
    SUCCESS = "success"
    FAILED = "failed"
    IN_PROGRESS = "in_progress"


@dataclass
class HistoryEntry:
    """Represents a history entry"""

    id: str  # Unique identifier (timestamp-based)
    job_type: str  # "conversion" or "repair"
    status: str  # "success", "failed", "in_progress"
    timestamp: str  # ISO format timestamp
    input_file: str  # Path to input file
    output_file: Optional[str] = None  # Path to output file
    format_from: Optional[str] = None  # Source format (for conversion)
    format_to: Optional[str] = None  # Target format (for conversion)
    error_message: Optional[str] = None  # Error message if failed
    duration_seconds: Optional[float] = None  # Duration in seconds
    file_size_input: Optional[int] = None  # Input file size in bytes
    file_size_output: Optional[int] = None  # Output file size in bytes

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)

    @staticmethod
    def from_dict(data: Dict) -> "HistoryEntry":
        """Create from dictionary"""
        return HistoryEntry(**data)


class HistoryManager:
    """Manages conversion and repair history"""

    def __init__(self, history_file: Optional[Path] = None):
        """
        Initialize history manager

        Args:
            history_file: Path to history JSON file
        """
        if history_file is None:
            config_dir = Path.home() / ".kindle_converter"
            config_dir.mkdir(parents=True, exist_ok=True)
            history_file = config_dir / "history.json"

        self.history_file = history_file
        self.entries: List[HistoryEntry] = []
        self.load()

    def load(self):
        """Load history from file"""
        if not self.history_file.exists():
            self.entries = []
            return

        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.entries = [HistoryEntry.from_dict(entry) for entry in data]
        except Exception:
            self.entries = []

    def save(self):
        """Save history to file"""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                data = [entry.to_dict() for entry in self.entries]
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def add_entry(self, entry: HistoryEntry):
        """
        Add entry to history

        Args:
            entry: HistoryEntry to add
        """
        self.entries.insert(0, entry)  # Add to beginning
        self.save()

    def get_all(self) -> List[HistoryEntry]:
        """Get all history entries"""
        return self.entries

    def get_by_type(self, job_type: JobType) -> List[HistoryEntry]:
        """Get entries by job type"""
        return [e for e in self.entries if e.job_type == job_type.value]

    def get_by_status(self, status: JobStatus) -> List[HistoryEntry]:
        """Get entries by status"""
        return [e for e in self.entries if e.status == status.value]

    def get_recent(self, limit: int = 10) -> List[HistoryEntry]:
        """Get recent entries"""
        return self.entries[:limit]

    def get_by_date_range(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[HistoryEntry]:
        """Get entries within date range"""
        filtered = []

        for entry in self.entries:
            try:
                entry_date = datetime.fromisoformat(entry.timestamp)

                if start_date and entry_date < start_date:
                    continue
                if end_date and entry_date > end_date:
                    continue

                filtered.append(entry)
            except Exception:
                continue

        return filtered

    def search(self, query: str) -> List[HistoryEntry]:
        """
        Search entries by filename

        Args:
            query: Search query

        Returns:
            List of matching entries
        """
        query_lower = query.lower()
        results = []

        for entry in self.entries:
            if query_lower in entry.input_file.lower():
                results.append(entry)
            elif entry.output_file and query_lower in entry.output_file.lower():
                results.append(entry)

        return results

    def delete_entry(self, entry_id: str):
        """Delete entry by ID"""
        self.entries = [e for e in self.entries if e.id != entry_id]
        self.save()

    def clear_all(self):
        """Clear all history"""
        self.entries = []
        self.save()

    def get_statistics(self) -> Dict:
        """Get history statistics"""
        total = len(self.entries)
        conversions = len([e for e in self.entries if e.job_type == JobType.CONVERSION.value])
        repairs = len([e for e in self.entries if e.job_type == JobType.REPAIR.value])
        successes = len([e for e in self.entries if e.status == JobStatus.SUCCESS.value])
        failures = len([e for e in self.entries if e.status == JobStatus.FAILED.value])

        return {
            "total": total,
            "conversions": conversions,
            "repairs": repairs,
            "successes": successes,
            "failures": failures,
            "success_rate": (successes / total * 100) if total > 0 else 0,
        }

    @staticmethod
    def create_entry(
        job_type: JobType,
        input_file: Path,
        output_file: Optional[Path] = None,
        format_from: Optional[str] = None,
        format_to: Optional[str] = None,
        status: JobStatus = JobStatus.SUCCESS,
        error_message: Optional[str] = None,
        duration_seconds: Optional[float] = None,
    ) -> HistoryEntry:
        """
        Create a new history entry

        Args:
            job_type: Type of job
            input_file: Input file path
            output_file: Output file path (optional)
            format_from: Source format (optional)
            format_to: Target format (optional)
            status: Job status
            error_message: Error message if failed
            duration_seconds: Duration in seconds

        Returns:
            HistoryEntry
        """
        # Generate unique ID
        entry_id = datetime.now().strftime("%Y%m%d%H%M%S%f")

        # Get file sizes
        file_size_input = None
        file_size_output = None

        try:
            if input_file.exists():
                file_size_input = input_file.stat().st_size
        except Exception:
            pass

        try:
            if output_file and output_file.exists():
                file_size_output = output_file.stat().st_size
        except Exception:
            pass

        return HistoryEntry(
            id=entry_id,
            job_type=job_type.value,
            status=status.value,
            timestamp=datetime.now().isoformat(),
            input_file=str(input_file),
            output_file=str(output_file) if output_file else None,
            format_from=format_from,
            format_to=format_to,
            error_message=error_message,
            duration_seconds=duration_seconds,
            file_size_input=file_size_input,
            file_size_output=file_size_output,
        )
