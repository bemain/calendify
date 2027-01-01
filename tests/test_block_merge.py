import datetime
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from calendify.event import Event, index_for_lesson
from calendify.source import Skola24Source


def _make_source(lessons_data: dict) -> Skola24Source:
    source = Skola24Source.__new__(Skola24Source)
    source.api = MagicMock()
    source.api.get_student_lessons.return_value = lessons_data
    source.student_id = "student-1"
    source.timezone = datetime.timezone.utc
    return source


def _lesson(guid: str, texts: list[str], start: str = "08:30:00", end: str = "09:30:00", day: int = 1):
    return {
        "guidId": guid,
        "dayOfWeekNumber": day,
        "timeStart": start,
        "timeEnd": end,
        "texts": texts,
    }


def _box_list(guids: list[str], color: str = "#0000FF") -> list[dict]:
    return [{"lessonGuids": [g], "bColor": color} for g in guids]


class TestIndexForLesson(unittest.TestCase):
    def test_check_title_flag(self):
        start = datetime.datetime(2026, 1, 5, 8, 30, tzinfo=datetime.timezone.utc)
        end = datetime.datetime(2026, 1, 5, 9, 30, tzinfo=datetime.timezone.utc)
        existing = [Event("1", "Math", "Teacher A\nRoom 1", start, end)]
        other = Event("2", "Physics", "Teacher B\nRoom 2", start, end)

        self.assertIsNone(index_for_lesson(other, existing, check_description=False))
        self.assertEqual(
            index_for_lesson(other, existing, check_title=False, check_description=False),
            0,
        )


class TestBlockLessonMerging(unittest.TestCase):
    def test_merges_block_lessons_with_different_titles(self):
        data = {
            "lessonInfo": [
                _lesson("g1", ["Math", "Block A", "Teacher A", "Room 1"]),
                _lesson("g2", ["Physics", "Block A", "Teacher B", "Room 2"]),
            ],
            "boxList": _box_list(["g1", "g2"]),
        }
        events = _make_source(data).get_events(2026, 2)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].title, "Math, Physics")
        self.assertEqual(events[0].description, "Teacher A, Teacher B\nRoom 1, Room 2")

    def test_deduplicates_repeated_titles_and_descriptions(self):
        data = {
            "lessonInfo": [
                _lesson("g1", ["Math", "Block A", "Teacher A", "Room 1"]),
                _lesson("g2", ["Physics", "Block A", "Teacher A", "Room 2"]),
                _lesson("g3", ["Math", "Block A", "Teacher B", "Room 1"]),
            ],
            "boxList": _box_list(["g1", "g2", "g3"]),
        }
        events = _make_source(data).get_events(2026, 2)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].title, "Math, Physics")
        self.assertEqual(events[0].description, "Teacher A, Teacher B\nRoom 1, Room 2")

    def test_does_not_merge_blocks_with_different_times(self):
        data = {
            "lessonInfo": [
                _lesson("g1", ["Math", "Block A", "Teacher A", "Room 1"], "08:30:00", "09:30:00"),
                _lesson("g2", ["Physics", "Block A", "Teacher B", "Room 2"], "09:45:00", "10:45:00"),
            ],
            "boxList": _box_list(["g1", "g2"]),
        }
        events = _make_source(data).get_events(2026, 2)

        self.assertEqual(len(events), 2)
        self.assertEqual([e.title for e in events], ["Math", "Physics"])

    def test_does_not_merge_non_block_lessons(self):
        data = {
            "lessonInfo": [
                _lesson("g1", ["Math", "Teacher A", "Room 1"]),
                _lesson("g2", ["Physics", "Teacher B", "Room 2"]),
            ],
            "boxList": _box_list(["g1", "g2"]),
        }
        events = _make_source(data).get_events(2026, 2)

        self.assertEqual(len(events), 2)
        self.assertEqual([e.title for e in events], ["Math", "Physics"])


if __name__ == "__main__":
    unittest.main()
