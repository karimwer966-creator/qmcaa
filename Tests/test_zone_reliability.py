#!/usr/bin/env python3
"""Deterministic checks of the offline, descriptive reliability table."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

path = Path(__file__).with_name('zone_reliability.py')
spec = importlib.util.spec_from_file_location('zone_reliability', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ZoneReliabilityTests(unittest.TestCase):
    def test_buckets_and_sample_suppression(self):
        rows = module.reliability([(0.0, 0), (0.5, 1), (1.0, 0)], 2, 2)
        self.assertEqual(rows[0]['n'], 1)
        self.assertIsNone(rows[0]['outcome_rate'])
        self.assertEqual(rows[1]['n'], 2)
        self.assertEqual(rows[1]['outcome_rate'], 0.5)
        self.assertEqual(module.reliability([], 2, 1)[0]['n'], 0)
        with self.assertRaises(ValueError):
            module.reliability([(float('nan'), 1)], 2, 1)

    def test_input_validation_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            csv = Path(directory) / 'events.csv'
            csv.write_text('event_id,score,outcome\na,0.2,1\nb,1,0\n', encoding='utf-8')
            self.assertEqual(module.read_events(csv), [(0.2, 1), (1.0, 0)])
            for body in ('a,nan,1\n', 'a,0.2,2\n', 'a,0.2,1\na,0.3,0\n', ',0.2,1\n'):
                csv.write_text('event_id,score,outcome\n' + body, encoding='utf-8')
                with self.assertRaises(ValueError):
                    module.read_events(csv)


if __name__ == '__main__':
    unittest.main()
