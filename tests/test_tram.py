"""Fictional, zipped GTFS fixtures. Tests exercise the same reader as the map."""

import csv
import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tram import analyse

DAY = "2027-03-03"
WEEK = "service_id monday tuesday wednesday thursday friday saturday sunday start_date end_date"


class ScheduleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "example.zip"
        self.trips, self.calls, self.exceptions, self.frequencies = [], [], [], []
        self.calendar = [
            ("wed", 0, 0, 1, 0, 0, 0, 0, "20270301", "20270331"),
            ("tue", 0, 1, 0, 0, 0, 0, 0, "20270301", "20270331"),
            ("expired", 1, 1, 1, 1, 1, 1, 1, "20270201", "20270228"),
        ]

    def ride(self, route, departure, arrival, service="wed", pickup="", drop="", stop="a"):
        trip = f"t{len(self.trips)}"
        self.trips.append((route, service, trip, "line-" + route))
        self.calls.extend([
            (trip, arrival, arrival, "uni", 30, "", drop),
            (trip, departure, departure, stop, 20, pickup, ""),
        ])
        return trip

    def run_query(self):
        with ZipFile(self.path, "w") as feed:
            def table(name, header, values):
                buf = io.StringIO()
                writer = csv.writer(buf)
                writer.writerow(header.split())
                writer.writerows(values)
                feed.writestr(name + ".txt", buf.getvalue().encode("utf-8-sig"))

            table("stops", "stop_id stop_name location_type", [
                ("a", "Example, St", ""), ("b", "Example, St", 0),
                ("uni", "University", ""), ("other", "Other", ""),
                ("parent", "Station", 1), ("entrance", "Entrance", 2),
            ])
            routes = sorted({t[0] for t in self.trips})
            table("routes", "route_id route_type", [(r, 0) for r in routes])
            table("trips", "route_id service_id trip_id shape_id", self.trips)
            table("stop_times", "trip_id arrival_time departure_time stop_id "
                  "stop_sequence pickup_type drop_off_type", self.calls)
            if self.calendar:
                table("calendar", WEEK, self.calendar)
            if self.exceptions:
                table("calendar_dates", "service_id date exception_type", self.exceptions)
            if self.frequencies:
                table("frequencies", "trip_id start_time end_time headway_secs", self.frequencies)
        return analyse(self.path, DAY, ["uni"])

    def test_later_departure_arrives_first_but_replacement_still_qualifies(self):
        self.ride("A", "08:02:00", "08:44:00")
        self.ride("B", "08:09:00", "08:39:00")
        report = self.run_query()
        best = report.results[None]["a"]
        self.assertEqual((best.trip.route_id, best.trip.departure, best.trip.arrival),
                         ("B", 29340, 31140))
        self.assertEqual(report.results["B"]["a"].status, "on_time")
        self.assertEqual(report.results["B"]["a"].trip.route_id, "A")
        self.assertEqual(report.results["A"]["a"], best)
        self.assertEqual(report.shapes["A"], {"line-A"})

    def test_deadline_and_window_are_inclusive_with_second_precision(self):
        self.ride("A", "08:00:00", "08:45:00")
        self.ride("B", "08:01:00", "08:46:00")
        self.ride("A", "07:59:59", "08:10:00")
        self.ride("A", "10:00:00", "10:01:00", stop="b")
        self.ride("B", "10:00:01", "10:02:00", stop="b")
        report = self.run_query()
        self.assertEqual(report.results[None]["a"].trip.arrival, 31500)
        self.assertEqual(report.results[None]["a"].status, "on_time")
        self.assertEqual(report.results["A"]["a"].status, "late")
        self.assertEqual(report.results[None]["b"].status, "late")
        self.assertEqual(report.results["A"]["b"].status, "no_service")
        for result in report.results.values():
            self.assertEqual(set(result), {"a", "b"})

    def test_one_second_after_deadline(self):
        self.ride("A", "08:33:21", "08:45:01")
        self.assertEqual(self.run_query().results[None]["a"].status, "late")

    def test_calendar_exceptions_permissions_and_date_range(self):
        self.ride("A", "08:05:00", "08:10:00")
        self.ride("A", "08:05:00", "08:11:00", service="expired")
        self.ride("A", "08:05:00", "08:12:00", service="extra", pickup="1")
        self.ride("A", "08:05:00", "08:13:00", service="extra", drop="1")
        self.ride("A", "08:05:00", "08:14:00", service="extra", pickup="2")
        self.ride("A", "08:05:00", "08:15:00", service="extra", drop="3")
        correct = self.ride("A", "08:05:00", "08:16:00", service="extra")
        self.exceptions = [("wed", "20270303", 2), ("extra", "20270303", 1)]
        self.assertEqual(self.run_query().results[None]["a"].trip.trip_id, correct)

    def test_extended_previous_service_day_and_exceptions_only_feed(self):
        self.calendar = []
        self.exceptions = [("special", "20270302", 1)]
        self.ride("A", "32:05:00", "32:20:00", service="special")
        trip = self.run_query().results[None]["a"].trip
        self.assertEqual((trip.service_date, trip.departure, trip.arrival),
                         ("2027-03-02", 29100, 30000))

    def test_spillover_uses_exceptions_on_its_own_date(self):
        self.exceptions = [("tue", "20270302", 2), ("special", "20270301", 1)]
        self.ride("A", "32:00:00", "32:08:00", service="tue")
        self.ride("B", "56:05:00", "56:20:00", service="special")
        self.ride("C", "08:01:00", "08:24:00")
        report = self.run_query()
        self.assertEqual(set(report.routes), {"B", "C"})
        self.assertEqual(report.results[None]["a"].trip.service_date, "2027-03-01")
        self.assertEqual(report.results["B"]["a"].trip.route_id, "C")

    def test_repeated_stops_and_unsorted_sequences(self):
        # The first uni is upstream, the second is drop-restricted. Only the
        # second visit to a can board, with arrival at the third uni.
        trip = self.ride("A", "08:01:00", "08:09:00", pickup="1", drop="1")
        self.calls.extend([
            (trip, "08:24:00", "08:24:00", "uni", 100, "", ""),
            (trip, "08:00:00", "08:00:00", "uni", 2, "", ""),
            (trip, "08:10:00", "08:11:00", "a", 40, "", ""),
            (trip, "08:30:00", "08:30:00", "b", 110, "", ""),
        ])
        report = self.run_query()
        self.assertEqual(set(report.stops), {"a"})
        winner = report.results[None]["a"].trip
        self.assertEqual((winner.sequence, winner.destination_sequence), (40, 100))
        self.assertEqual(winner.arrival - winner.departure, 13 * 60)

    def test_ties_do_not_depend_on_file_order(self):
        self.ride("Z", "08:01:00", "08:23:00")
        self.ride("B", "08:02:00", "08:23:00")
        self.ride("A", "08:01:00", "08:23:00")
        first = self.run_query()
        self.trips.reverse()
        self.calls.reverse()
        self.assertEqual(first.results, self.run_query().results)
        self.assertEqual(first.results[None]["a"].trip.route_id, "A")

    def test_scope_uses_platform_ids_and_regular_all_day_boardings(self):
        self.ride("A", "11:00:00", "11:10:00")
        self.ride("A", "11:09:00", "11:15:00")
        self.ride("A", "12:00:00", "12:10:00", stop="b")
        for stop in ("parent", "entrance", "uni"):
            self.ride("A", "08:00:00", "08:10:00", stop=stop)
        self.ride("B", "08:00:00", "08:10:00", stop="other", pickup="1")
        report = self.run_query()
        self.assertEqual(set(report.stops), {"a", "b"})
        self.assertEqual(report.results[None]["a"].status, "no_service")

    def test_missing_times_affect_only_plausible_direct_trips(self):
        self.ride("A", "", "08:12:00")
        self.ride("B", "08:05:00", "")
        self.ride("C", "07:50:00", "", stop="b")
        self.ride("C", "", "07:59:00", stop="b")
        self.ride("D", "08:05:00", "08:50:00", stop="b")
        results = self.run_query().results
        self.assertEqual(results[None]["a"].status, "uncertain")
        self.assertIn("missing_arrival", results["A"]["a"].gaps)
        self.assertIn("missing_departure", results["B"]["a"].gaps)
        self.assertEqual(results[None]["b"].status, "late")
        self.assertFalse(results[None]["b"].gaps)

    def test_frequency_template_is_never_a_scheduled_ride(self):
        template = self.ride("F", "07:00:00", "07:12:00")
        self.calls.append((template, "06:55:00", "06:55:00", "b", 10, "", ""))
        self.frequencies = [(template, "07:50:00", "07:56:00", 120)]
        self.ride("A", "08:20:00", "08:30:00")
        results = self.run_query().results
        self.assertEqual(results[None]["a"].status, "on_time")
        self.assertEqual(results[None]["a"].trip.route_id, "A")
        self.assertEqual(results["A"]["a"].status, "uncertain")
        self.assertIn("frequency", results["A"]["a"].gaps)
        self.assertEqual(results[None]["b"].status, "no_service")
        self.assertFalse(results["F"]["a"].gaps)

    def test_removing_a_gap_can_resolve_uncertainty_without_a_faster_arrival(self):
        self.ride("A", "08:05:00", "")
        self.ride("B", "08:08:00", "08:47:00")
        results = self.run_query().results
        self.assertEqual(results[None]["a"].status, "uncertain")
        self.assertEqual(results["A"]["a"].status, "late")
        self.assertEqual(results[None]["a"].trip, results["A"]["a"].trip)
        self.assertEqual(results["B"]["a"].status, "uncertain")
        self.assertIsNone(results["B"]["a"].trip)

    def test_missing_later_departure_cannot_improve_known_qualifying_arrival(self):
        self.ride("A", "", "08:41:00")
        self.ride("B", "08:08:00", "08:37:00")
        results = self.run_query().results
        self.assertFalse(results[None]["a"].gaps)
        self.assertEqual(results["B"]["a"].status, "uncertain")


if __name__ == "__main__":
    unittest.main()
