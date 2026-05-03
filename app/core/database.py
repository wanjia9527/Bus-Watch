# app/core/database.py
import sqlite3
import csv
from typing import Optional, Dict, Any
from pathlib import Path


class BusDataDB:
    """SQLite database manager for bus line and station data."""

    def __init__(self, db_path: str = "data/bus_data.db"):
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        """创建 lines、stations、unique_stations 三张表"""
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_id TEXT NOT NULL,
                line_name TEXT,
                direction INTEGER,
                direction_name TEXT,
                begin_station TEXT,
                end_station TEXT,
                up_begin_station TEXT,
                up_end_station TEXT,
                down_begin_station TEXT,
                down_end_station TEXT,
                up_begin_time TEXT,
                up_end_time TEXT,
                down_begin_time TEXT,
                down_end_time TEXT,
                loop_line INTEGER,
                support_realtime INTEGER,
                station_count INTEGER,
                first_station_id TEXT,
                last_station_id TEXT
            );

            CREATE TABLE IF NOT EXISTS stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_id TEXT NOT NULL,
                line_name TEXT,
                direction INTEGER,
                direction_name TEXT,
                station_sort INTEGER,
                station_id TEXT,
                station_name TEXT,
                longitude REAL,
                latitude REAL
            );

            CREATE TABLE IF NOT EXISTS unique_stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                station_id TEXT UNIQUE,
                station_name TEXT,
                longitude REAL,
                latitude REAL,
                lines TEXT
            );
        """)
        self.conn.commit()

    def import_from_csv(self, lines_csv: str, stations_csv: str):
        """从 CSV 文件导入线路和站点数据"""
        # Clear existing data to prevent duplicates on repeated imports
        self.conn.execute("DELETE FROM lines")
        self.conn.execute("DELETE FROM stations")
        self.conn.execute("DELETE FROM unique_stations")
        self.conn.commit()

        # Import lines
        lines_rows = []
        with open(lines_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                lines_rows.append((
                    row["line_id"], row["line_name"],
                    int(row["direction"]), row["direction_name"],
                    row["begin_station"], row["end_station"],
                    row["up_begin_station"], row["up_end_station"],
                    row["down_begin_station"], row["down_end_station"],
                    row["up_begin_time"], row["up_end_time"],
                    row["down_begin_time"], row["down_end_time"],
                    int(row["loop_line"]), int(row["support_realtime"]),
                    int(row["station_count"]),
                    row["first_station_id"], row["last_station_id"],
                ))
        self.conn.executemany(
            """INSERT INTO lines
               (line_id, line_name, direction, direction_name,
                begin_station, end_station,
                up_begin_station, up_end_station,
                down_begin_station, down_end_station,
                up_begin_time, up_end_time,
                down_begin_time, down_end_time,
                loop_line, support_realtime,
                station_count, first_station_id, last_station_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            lines_rows,
        )
        self.conn.commit()

        # Import stations and build unique_stations
        unique_stations: Dict[str, Dict[str, Any]] = {}
        stations_rows = []

        with open(stations_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sid = row["station_id"]
                line_id = row["line_id"]

                stations_rows.append((
                    line_id, row["line_name"],
                    int(row["direction"]), row["direction_name"],
                    int(row["station_sort"]), sid,
                    row["station_name"],
                    float(row["longitude"]), float(row["latitude"]),
                ))

                # Accumulate unique stations with their line info
                if sid not in unique_stations:
                    unique_stations[sid] = {
                        "station_name": row["station_name"],
                        "longitude": float(row["longitude"]),
                        "latitude": float(row["latitude"]),
                        "lines": set(),
                    }
                unique_stations[sid]["lines"].add(line_id)

        self.conn.executemany(
            """INSERT INTO stations
               (line_id, line_name, direction, direction_name,
                station_sort, station_id, station_name,
                longitude, latitude)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            stations_rows,
        )
        self.conn.commit()

        # Insert unique_stations
        unique_rows = []
        for sid, info in unique_stations.items():
            lines_str = ",".join(sorted(info["lines"]))
            unique_rows.append((
                sid, info["station_name"], info["longitude"],
                info["latitude"], lines_str,
            ))
        self.conn.executemany(
            """INSERT INTO unique_stations
               (station_id, station_name, longitude, latitude, lines)
               VALUES (?,?,?,?,?)""",
            unique_rows,
        )
        self.conn.commit()

    def get_line(self, line_id: str, direction: int) -> Optional[Dict[str, Any]]:
        """查询指定线路信息"""
        cursor = self.conn.execute(
            "SELECT * FROM lines WHERE line_id = ? AND direction = ?",
            (line_id, direction),
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_station(self, line_id: str, direction: int,
                    station_sort: int) -> Optional[Dict[str, Any]]:
        """查询指定站点信息"""
        cursor = self.conn.execute(
            "SELECT * FROM stations WHERE line_id = ? AND direction = ? AND station_sort = ?",
            (line_id, direction, station_sort),
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def close(self):
        """关闭数据库连接"""
        self.conn.close()

    def __del__(self):
        """关闭数据库连接"""
        if hasattr(self, "conn"):
            self.conn.close()
