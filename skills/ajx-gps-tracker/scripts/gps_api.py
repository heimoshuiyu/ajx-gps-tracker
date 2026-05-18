#!/usr/bin/env python3
"""
安捷星 (AJX) GPS 车辆管理系统 API 封装

用于查询 cn126.net (安捷星) GPS 车辆管理系统的车辆数据。

配置方式（三选一）：
  1. 环境变量：AJX_GPS_USER + AJX_GPS_PASS
  2. 配置文件：脚本同目录下 .env 文件，内容为 AJX_GPS_USER=xxx\nAJX_GPS_PASS=xxx
  3. 命令行参数：python gps_api.py login <用户名> <密码>

用法：
  python gps_api.py login [用户名] [密码]   # 登录（可选，后续命令会自动登录）
  python gps_api.py cars                    # 所有车辆实时位置
  python gps_api.py car <车牌号或ID>         # 单车详情
  python gps_api.py track <车牌号或ID> <开始时间> <结束时间>  # 历史轨迹
  python gps_api.py status                   # 车辆状态总览
  python gps_api.py find <关键词>            # 搜索车辆（按车牌模糊匹配）
"""

import sys
import os
import json
import re
import math
import random
import urllib.request
import urllib.parse
import http.cookiejar
from html.parser import HTMLParser

BASE_URL = os.environ.get("AJX_GPS_URL", "http://gps.cn126.net")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COOKIE_FILE = os.path.join(SCRIPT_DIR, ".ajx_gps_session")
CONFIG_FILE = os.path.join(SCRIPT_DIR, ".env")


def _load_config():
    """从环境变量或 .env 文件加载配置"""
    user = os.environ.get("AJX_GPS_USER", "")
    pwd = os.environ.get("AJX_GPS_PASS", "")

    if not user and os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            for line in f:
                line = line.strip()
                if line.startswith("AJX_GPS_USER="):
                    user = line.split("=", 1)[1].strip()
                elif line.startswith("AJX_GPS_PASS="):
                    pwd = line.split("=", 1)[1].strip()

    return user, pwd


class HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text_parts = []

    def handle_data(self, data):
        self.text_parts.append(data)

    def get_text(self):
        return "".join(self.text_parts).strip()


def strip_html(html_str):
    ext = HTMLTextExtractor()
    ext.feed(html_str)
    return ext.get_text()


class GPSClient:
    def __init__(self):
        self.cj = http.cookiejar.LWPCookieJar()
        self._load_cookies()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj)
        )

    def _load_cookies(self):
        if os.path.exists(COOKIE_FILE):
            try:
                self.cj.load(COOKIE_FILE, ignore_discard=True, ignore_expires=True)
            except Exception:
                pass

    def _save_cookies(self):
        try:
            self.cj.save(COOKIE_FILE, ignore_discard=True, ignore_expires=True)
        except Exception:
            pass

    def _is_logged_in(self):
        try:
            url = f"{BASE_URL}/getpostd.asp?r={random.random()}&isnew=1&carnolist=,1,"
            resp = self.opener.open(url, timeout=10)
            data = resp.read().decode("utf-8", errors="replace")
            return "登录超时" not in data
        except Exception:
            return False

    def login(self, username=None, password=None):
        """登录系统"""
        if not username or not password:
            username, password = _load_config()

        if not username or not password:
            return {
                "success": False,
                "message": "未配置账号。请设置环境变量 AJX_GPS_USER/AJX_GPS_PASS，"
                           "或在脚本同目录创建 .env 文件，或通过命令行传入用户名密码。"
            }

        # 访问首页获取 session
        self.opener.open(f"{BASE_URL}/", timeout=10)

        post_data = urllib.parse.urlencode({
            "uid": username,
            "pwd": password,
            "reload": "1",
            "erralert": "1"
        }).encode("utf-8")

        req = urllib.request.Request(f"{BASE_URL}/login.asp", data=post_data)
        resp = self.opener.open(req, timeout=10)
        resp.read()

        self._save_cookies()

        if self._is_logged_in():
            return {"success": True, "message": "登录成功"}
        else:
            return {"success": False, "message": "登录失败，请检查用户名密码"}

    def _ensure_login(self):
        if not self._is_logged_in():
            result = self.login()
            if not result["success"]:
                raise Exception(f"无法登录 GPS 系统: {result['message']}")

    def _get(self, path):
        self._ensure_login()
        sep = "&" if "?" in path else "?"
        url = f"{BASE_URL}/{path}{sep}r={random.random()}"
        resp = self.opener.open(url, timeout=15)
        return resp.read().decode("utf-8", errors="replace")

    def get_all_positions(self):
        """获取所有车辆的实时位置"""
        pos_page = self._get("pos.asp")

        car_ids = re.findall(r'selectElement\((\d+),', pos_page)
        if not car_ids:
            match = re.search(r'cargpslist.*?value="([^"]*)"', pos_page)
            if match:
                car_ids = [x for x in match.group(1).split(",") if x.strip()]

        if not car_ids:
            return {"error": "未找到车辆列表"}

        carnolist = "," + ",".join(car_ids) + ","
        data = self._get(f"getpostd.asp?isnew=1&carnolist={carnolist}")

        if "登录超时" in data or not data.strip():
            return {"error": "会话过期，请重新登录"}

        return self._parse_positions(data)

    def _parse_positions(self, data):
        parts = data.strip().split(",")
        if len(parts) < 8:
            return {"error": "数据格式异常", "raw": data}

        count = int(parts[0])
        cars = []
        for i in range(count):
            base = 1 + i * 7
            if base + 6 >= len(parts):
                break
            course = int(parts[base + 4]) if parts[base + 4] else 0
            acc = int(parts[base + 6])
            car = {
                "id": parts[base],
                "plate": parts[base + 1],
                "lng": float(parts[base + 2]),
                "lat": float(parts[base + 3]),
                "course": course,
                "cartype": int(parts[base + 5]),
                "acc": acc,
                "engine": "ignition_on" if acc == 1 else "ignition_off",
                "status": "moving" if acc == 1 else "parked",
                "direction": self._course_to_direction(course),
            }
            cars.append(car)

        return {
            "total": count,
            "online": sum(1 for c in cars if c["acc"] == 1),
            "offline": sum(1 for c in cars if c["acc"] == 0),
            "cars": cars
        }

    def _course_to_direction(self, course):
        directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
        idx = round(course / 45) % 8
        return directions[idx]

    def get_car_detail(self, car_id_or_plate):
        car_id = self._resolve_car_id(car_id_or_plate)
        if not car_id:
            return {"error": f"Vehicle not found: {car_id_or_plate}"}

        data = self._get(f"getposinfo.asp?id={car_id}")

        if "登录超时" in data:
            return {"error": "Session expired"}

        return self._parse_car_detail(data, car_id)

    def _parse_car_detail(self, html, car_id):
        info = {"id": car_id}

        plate_match = re.findall(r'<b>([\w\-]+)</b>', html)
        if plate_match:
            info["plate"] = plate_match[0]

        dev_match = re.search(r'设备编号：(\d+)', html)
        if dev_match:
            info["device_id"] = dev_match.group(1)

        addr_match = re.search(r"tdinfoaddr[^>]*>([^<]+)", html)
        if addr_match:
            info["address"] = addr_match.group(1).rstrip(".")

        lat_match = re.search(r'北纬:</td><td[^>]*>([\d.]+)', html)
        lng_match = re.search(r'东经:</td><td[^>]*>([\d.]+)', html)
        if lat_match:
            info["lat"] = float(lat_match.group(1))
        if lng_match:
            info["lng"] = float(lng_match.group(1))

        speed_match = re.search(r'速度:</td><td[^>]*>(\d+)', html)
        if speed_match:
            info["speed_kmh"] = int(speed_match.group(1))

        mile_match = re.search(r'里程:</td><td[^>]*>([\d.]+)', html)
        if mile_match:
            info["mileage_km"] = float(mile_match.group(1))

        dir_match = re.search(r'行驶方向:</td><td[^>]*>([^<]+)', html)
        if dir_match:
            info["direction"] = dir_match.group(1).strip()

        ign_match = re.search(r'点火开关:</td><td[^>]*>(\S+)', html)
        if ign_match:
            info["engine"] = "ignition_on" if ("点火" in ign_match.group(1) and "未" not in ign_match.group(1)) else "ignition_off"

        sat_match = re.search(r'卫星:</td><td[^>]*>(\d+)', html)
        if sat_match:
            info["satellites"] = int(sat_match.group(1))

        time_match = re.search(r'最新上报:</td><td[^>]*>(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', html)
        if time_match:
            info["last_report"] = time_match.group(1)

        power_match = re.search(r'电源状态:</td><td[^>]*>([\s\S]*?)</td>', html)
        if power_match:
            info["power"] = strip_html(power_match.group(1)).strip()

        return info

    def get_track(self, car_id_or_plate, btime, etime):
        car_id = self._resolve_car_id(car_id_or_plate)
        if not car_id:
            return {"error": f"Vehicle not found: {car_id_or_plate}"}

        data = self._get(f"gettrack.asp?iswx=0&id={car_id}&btime={urllib.parse.quote(btime)}&etime={urllib.parse.quote(etime)}")

        if data == "NULL" or not data.strip():
            return {"message": "No track data for this period"}

        return self._parse_track(data)

    def _parse_track(self, data):
        parts = data.split(",")
        if len(parts) < 12:
            return {"error": "Data format error", "raw": data[:200]}

        start_addr = parts[0]
        end_addr = parts[1]

        track_points = []
        i = 6
        while i + 5 < len(parts):
            point = {
                "lng": float(parts[i]),
                "lat": float(parts[i + 1]),
                "course": float(parts[i + 2]),
                "mileage_km": round(float(parts[i + 3]) / 1000, 2),
                "time": parts[i + 4],
                "speed_kmh": float(parts[i + 5]),
            }
            track_points.append(point)
            i += 6

        return {
            "start_address": start_addr,
            "end_address": end_addr,
            "point_count": len(track_points),
            "points": track_points,
            "start_time": track_points[0]["time"] if track_points else None,
            "end_time": track_points[-1]["time"] if track_points else None,
            "total_km": round(track_points[-1]["mileage_km"] - track_points[0]["mileage_km"], 2) if len(track_points) >= 2 else 0,
            "max_speed_kmh": max((p["speed_kmh"] for p in track_points), default=0),
        }

    def _resolve_car_id(self, car_id_or_plate):
        if car_id_or_plate.isdigit():
            return car_id_or_plate

        positions = self.get_all_positions()
        if "cars" not in positions:
            return None

        plate = car_id_or_plate.upper().replace(" ", "")
        for car in positions["cars"]:
            car_plate = car["plate"].upper().replace(" ", "").replace("-", "")
            if plate in car_plate or car_plate in plate:
                return car["id"]

        return None

    def get_status(self):
        positions = self.get_all_positions()
        if "error" in positions:
            return positions

        cars = positions.get("cars", [])
        return {
            "total": positions["total"],
            "online": positions["online"],
            "offline": positions["offline"],
            "moving": [c for c in cars if c["acc"] == 1],
            "parked": [c for c in cars if c["acc"] == 0],
        }

    def find_car(self, keyword):
        """按关键词搜索车辆"""
        positions = self.get_all_positions()
        if "error" in positions:
            return positions

        keyword = keyword.upper().replace(" ", "")
        matches = []
        for car in positions["cars"]:
            plate = car["plate"].upper().replace(" ", "").replace("-", "")
            if keyword in plate or plate in keyword:
                matches.append(car)

        return {
            "keyword": keyword,
            "matches": len(matches),
            "cars": matches
        }

    def find_nearest(self, lat, lng, limit=5):
        """查找距离指定坐标最近的车辆"""
        positions = self.get_all_positions()
        if "error" in positions:
            return positions

        def haversine(lat1, lon1, lat2, lon2):
            R = 6371
            dlat = math.radians(lat2 - lat1)
            dlon = math.radians(lon2 - lon1)
            a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
            return R * 2 * math.asin(math.sqrt(a))

        results = []
        for car in positions["cars"]:
            d = haversine(lat, lng, car["lat"], car["lng"])
            results.append({**car, "distance_km": round(d, 1)})

        results.sort(key=lambda x: x["distance_km"])
        return {
            "target": {"lat": lat, "lng": lng},
            "nearest": results[:limit]
        }


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    client = GPSClient()
    cmd = sys.argv[1]

    if cmd == "login":
        user = sys.argv[2] if len(sys.argv) > 2 else None
        pwd = sys.argv[3] if len(sys.argv) > 3 else None
        result = client.login(user, pwd)
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif cmd == "cars":
        result = client.get_all_positions()
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif cmd == "car":
        if len(sys.argv) < 3:
            print("Usage: gps_api.py car <plate_or_id>")
            sys.exit(1)
        result = client.get_car_detail(sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif cmd == "track":
        if len(sys.argv) < 5:
            print("Usage: gps_api.py track <plate_or_id> <start_time> <end_time>")
            print("Example: gps_api.py track 京A12345 '2026-05-18 00:00' '2026-05-18 15:00'")
            sys.exit(1)
        result = client.get_track(sys.argv[2], sys.argv[3], sys.argv[4])
        if "points" in result and len(result["points"]) > 20:
            summary = {k: v for k, v in result.items() if k != "points"}
            summary["points_preview"] = result["points"][:5]
            summary["points_tail"] = result["points"][-5:]
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))

    elif cmd == "status":
        result = client.get_status()
        if "error" not in result:
            output = {
                "total": result["total"],
                "online": result["online"],
                "offline": result["offline"],
                "moving_cars": [{"plate": c["plate"], "lng": c["lng"], "lat": c["lat"], "direction": c["direction"]} for c in result["moving"]],
                "parked_cars": [{"plate": c["plate"], "lng": c["lng"], "lat": c["lat"]} for c in result["parked"]],
            }
            print(json.dumps(output, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))

    elif cmd == "find":
        if len(sys.argv) < 3:
            print("Usage: gps_api.py find <keyword>")
            sys.exit(1)
        result = client.find_car(sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif cmd == "nearest":
        if len(sys.argv) < 4:
            print("Usage: gps_api.py nearest <lat> <lng> [limit]")
            print("Example: gps_api.py nearest 22.27 113.58 5")
            sys.exit(1)
        lat = float(sys.argv[2])
        lng = float(sys.argv[3])
        limit = int(sys.argv[4]) if len(sys.argv) > 4 else 5
        result = client.find_nearest(lat, lng, limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))

    else:
        print(f"Unknown command: {cmd}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
