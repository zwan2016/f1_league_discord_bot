"""Wire fixtures use documented offsets, independently of ctypes serializers."""
import asyncio
from contextlib import closing
import sqlite3
import struct
import tempfile
import unittest
from pathlib import Path

from bot.utils.db import get_lap_snapshots
from udp_capture.packets import resolve
from udp_capture.recorder import Recorder
from visualizer.race_animation import TEAM_NAMES, TEAM_COLOURS, _load_flag


def packet(fmt, packet_id, size, time=1.0):
    data = bytearray(size)
    # game_year deliberately stays 25, including for native 2026 format.
    struct.pack_into("<HBBBBBQfIIBB", data, 0, fmt, 25, 1, 0, 1,
                     packet_id, 123, time, 1, 1, 0, 255)
    return data


class SeasonPackTests(unittest.TestCase):
    def test_record_both_formats(self):
        for fmt, count, participant_size, sizes, audi, cadillac in (
            (2025, 22, 57, (753, 1284, 1239, 1285, 1042), 229, 230),
            (2026, 24, 60, (926, 1470, 1445, 1399, 1134), 485, 486),
        ):
            with self.subTest(fmt=fmt), tempfile.TemporaryDirectory() as tmp:
                path = str(Path(tmp) / "race.db")
                recorder = Recorder(path)
                session = packet(fmt, 1, sizes[0])
                session[32] = 5  # totalLaps
                session[35] = 15  # Race (sprint shootouts occupy IDs 10..14)
                session[36] = 42  # Madrid
                recorder.handle_session(resolve(session))

                participants = packet(fmt, 4, sizes[1])
                participants[29] = count
                for i in range(count):
                    start = 30 + participant_size * i
                    team = cadillac if i >= count - 2 else audi
                    if fmt == 2026:
                        struct.pack_into("<HHH", participants, start + 1, 65535, i, team)
                        name_offset = 10
                    else:
                        struct.pack_into("<BBB", participants, start + 1, 255, i, team)
                        name_offset = 7
                    name = f"Driver {i}".encode()
                    participants[start + name_offset:start + name_offset + len(name)] = name
                recorder.handle_participants(resolve(participants))

                status = packet(fmt, 7, sizes[2])
                for i in range(count):
                    status[29 + i * (59 if fmt == 2026 else 55) + 26] = 18
                recorder.handle_car_status(resolve(status))

                laps = packet(fmt, 2, sizes[3])
                for i in range(count):
                    start = 29 + i * 57
                    struct.pack_into("<f", laps, start + 24, 5400 - i * 10)
                    laps[start + 32] = i + 1
                    laps[start + 33] = 1
                    laps[start + 45] = 2
                recorder.handle_lap_data(resolve(laps))

                final = packet(fmt, 8, sizes[4])
                final[29] = count
                for i in range(count):
                    start = 30 + i * 46
                    final[start] = i + 1
                    final[start + 5] = 3
                    struct.pack_into("<I", final, start + 7, 90000 + i)
                recorder.handle_final_classification(resolve(final))
                recorder.close()

                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT track_name, session_type FROM sessions").fetchone(), ("Madrid", "R"))
                    self.assertEqual(db.execute("SELECT name, team_id FROM participants WHERE car_index=?", (count - 1,)).fetchone(), (f"Driver {count - 1}", cadillac))
                    self.assertEqual(db.execute("SELECT count(*) FROM final_classification").fetchone()[0], count)
                snapshots = asyncio.run(get_lap_snapshots(path, 123))
                self.assertEqual(len(snapshots), count)
                self.assertEqual(snapshots[-1]["tyre_compound"], 18)
                self.assertEqual(snapshots[-1]["total_distance"], 5400 - (count - 1) * 10)
                self.assertEqual(TEAM_NAMES[snapshots[-1]["team_id"]], "Cadillac")

    def test_reject_wrong_format_version_and_truncated_packets(self):
        for data in (packet(2024, 4, 1470), packet(2026, 4, 1469),
                     packet(2025, 4, 1470), packet(2026, 4, 1471)):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                resolve(data)
        data = packet(2026, 4, 1470)
        data[5] = 2
        with self.assertRaises(ValueError):
            resolve(data)

    def test_team_identity_and_madrid_flag(self):
        for base in (220, 476):
            self.assertEqual(TEAM_NAMES[base + 9], "Audi")
            self.assertEqual(TEAM_NAMES[base + 10], "Cadillac")
            self.assertEqual(TEAM_NAMES[base + 6], "Racing Bulls")
            self.assertEqual(len({TEAM_COLOURS[base + i] for i in range(11)}), 11)
        self.assertEqual(TEAM_NAMES[9], "Kick Sauber")
        self.assertIsNotNone(_load_flag(42))
        self.assertIsNotNone(_load_flag(-1, "MADRING"))


if __name__ == "__main__":
    unittest.main()
