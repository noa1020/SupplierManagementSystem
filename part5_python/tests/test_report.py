"""Tests for the Part 5 delivery report."""

import json
import unittest
from pathlib import Path

from delivery_report import build_delivery_report

DATA_FILE = Path(__file__).resolve().parents[2] / "task_data.json"


def record(id_: str, supplier: str | None = "S", due: str | None = "2026-05-10",
           delivered: str | None = "2026-05-10") -> dict:
    return {"id": id_, "supplier": supplier, "due": due, "delivered": delivered}


def summary(report) -> list[tuple[str, int, int, float]]:
    return [(s.supplier, s.deliveries, s.on_time, s.on_time_percent) for s in report.suppliers]


def rejections(report) -> list[tuple[str, str]]:
    return [(r.record_id, r.reason) for r in report.rejected]


class AcceptanceTests(unittest.TestCase):
    """The provided delivery_log, checked by hand record by record."""

    def setUp(self) -> None:
        log = json.loads(DATA_FILE.read_text(encoding="utf-8"))["delivery_log"]
        self.report = build_delivery_report(log)

    def test_supplier_stats(self) -> None:
        self.assertEqual(summary(self.report), [
            ("Gamma Plastics", 3, 1, 33.3),    # D07 late, D09 late, D11 on time
            ("Alpha Components", 3, 2, 66.7),  # D01 on time, D02 late, D03 on time
            ("Beta Logistics", 4, 3, 75.0),    # D04, D06, D14 on time; D05 late
        ])

    def test_pending(self) -> None:
        self.assertEqual(self.report.pending, 1)  # D12

    def test_rejected(self) -> None:
        self.assertEqual(rejections(self.report), [
            ("D05", "duplicate of an earlier record with id D05"),
            ("D08", "invalid due date '2026-06-31', expected YYYY-MM-DD"),
            ("D10", "missing supplier"),
            ("D13", "invalid delivered date '15/08/2026', expected YYYY-MM-DD"),
        ])


class OnTimeRules(unittest.TestCase):

    def test_delivery_on_the_due_date_is_on_time(self) -> None:
        report = build_delivery_report([
            record("1", due="2026-05-10", delivered="2026-05-10"),
            record("2", due="2026-05-10", delivered="2026-05-11"),
        ])
        self.assertEqual(summary(report), [("S", 2, 1, 50.0)])

    def test_pending_records_are_counted_but_not_in_the_rate(self) -> None:
        report = build_delivery_report([
            record("1", delivered="2026-05-09"),
            record("2", delivered=None),
            {"id": "3", "supplier": "S", "due": "2026-05-10"},  # no "delivered" key
        ])
        self.assertEqual(summary(report), [("S", 1, 1, 100.0)])
        self.assertEqual(report.pending, 2)

    def test_supplier_with_only_pending_records_is_not_listed(self) -> None:
        report = build_delivery_report([record("1", delivered=None)])
        self.assertEqual(report.suppliers, [])
        self.assertEqual(report.pending, 1)

    def test_sorted_from_lowest_rate_then_by_name(self) -> None:
        report = build_delivery_report([
            record("1", supplier="B", delivered="2026-05-09"),
            record("2", supplier="C", delivered="2026-05-11"),
            record("3", supplier="A", delivered="2026-05-09"),
        ])
        self.assertEqual([s.supplier for s in report.suppliers], ["C", "A", "B"])


class SupplierNames(unittest.TestCase):

    def test_spellings_that_differ_in_case_or_spaces_are_one_supplier(self) -> None:
        report = build_delivery_report([
            record("1", supplier="Alpha Components"),
            record("2", supplier="  alpha   components "),
            record("3", supplier="ALPHA COMPONENTS"),
            record("4", supplier="Alpha Components"),
        ])
        self.assertEqual(summary(report), [("Alpha Components", 4, 4, 100.0)])

    def test_missing_or_blank_supplier_is_rejected(self) -> None:
        report = build_delivery_report([
            record("1", supplier=None),
            record("2", supplier="   "),
            {"id": "3", "due": "2026-05-10", "delivered": "2026-05-10"},
        ])
        self.assertEqual(report.suppliers, [])
        self.assertEqual({r.reason for r in report.rejected}, {"missing supplier"})


class DateValidation(unittest.TestCase):

    def test_dates_not_in_yyyy_mm_dd_are_rejected(self) -> None:
        for bad in ["15/08/2026", "2026-06-31", "2026-8-15", "20260815",
                    " 2026-08-15", "2026-08-15T00:00", "", 20260815]:
            with self.subTest(bad=bad):
                for field in ("due", "delivered"):
                    report = build_delivery_report([{**record("1"), field: bad}])
                    self.assertEqual(report.suppliers, [])
                    self.assertEqual(len(report.rejected), 1)
                    self.assertIn(f"invalid {field} date", report.rejected[0].reason)

    def test_missing_due_date_is_rejected(self) -> None:
        report = build_delivery_report([record("1", due=None)])
        self.assertEqual(rejections(report), [("1", "missing due date")])


class Duplicates(unittest.TestCase):

    def test_exact_duplicate_is_counted_once_and_reported(self) -> None:
        report = build_delivery_report([
            record("1", delivered="2026-05-11"),
            record("1", delivered="2026-05-11"),
        ])
        self.assertEqual(summary(report), [("S", 1, 0, 0.0)])
        self.assertEqual(rejections(report), [("1", "duplicate of an earlier record with id 1")])

    def test_conflicting_records_with_the_same_id_are_all_rejected(self) -> None:
        report = build_delivery_report([
            record("1", delivered="2026-05-09"),
            record("2"),
            record("1", delivered="2026-05-20"),
        ])
        self.assertEqual(summary(report), [("S", 1, 1, 100.0)])  # only record 2
        self.assertEqual(rejections(report), [
            ("1", "conflicting records with id 1"),
            ("1", "conflicting records with id 1"),
        ])

    def test_invalid_copy_does_not_hide_a_valid_record(self) -> None:
        report = build_delivery_report([
            record("1", delivered="15/05/2026"),
            record("1", delivered="2026-05-09"),
        ])
        self.assertEqual(summary(report), [("S", 1, 1, 100.0)])
        self.assertEqual(len(report.rejected), 1)


class MalformedRecords(unittest.TestCase):

    def test_missing_id_and_non_object_records_are_rejected(self) -> None:
        report = build_delivery_report([record(None), record(7), "D99", None])
        self.assertEqual([r.reason for r in report.rejected], [
            "missing id",
            "id must be text, got 7",
            "record is not an object",
            "record is not an object",
        ])

    def test_empty_log(self) -> None:
        report = build_delivery_report([])
        self.assertEqual((report.suppliers, report.pending, report.rejected), ([], 0, []))


if __name__ == "__main__":
    unittest.main()
