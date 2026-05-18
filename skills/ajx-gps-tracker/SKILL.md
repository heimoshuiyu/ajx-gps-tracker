---
name: ajx-gps-tracker
description: Query AJX (安捷星) GPS vehicle tracking system (cn126.net). Look up real-time vehicle positions, status, addresses, and historical tracks by license plate.
---

# AJX GPS Tracker

Query the AJX (安捷星) GPS vehicle tracking system for real-time vehicle locations, status, and historical tracks.

## Setup

This skill uses a Python script to communicate with the AJX GPS system API.

### Authentication

Configure your AJX GPS credentials using one of these methods:

**Option 1: Environment variables**
```bash
export AJX_GPS_USER="your_username"
export AJX_GPS_PASS="your_password"
```

**Option 2: .env file** (in the scripts directory)
```
AJX_GPS_USER=your_username
AJX_GPS_PASS=your_password
```

**Option 3: Command line**
```bash
python gps_api.py login your_username your_password
```

The script automatically handles session management and cookie persistence.

## Available Commands

All commands use the script at `skills/ajx-gps-tracker/scripts/gps_api.py`.

### status — Fleet Overview

```bash
python skills/ajx-gps-tracker/scripts/gps_api.py status
```

Returns total vehicles, online/offline counts, and lists of moving/parked vehicles.

### car — Single Vehicle Detail (Most Common)

```bash
python skills/ajx-gps-tracker/scripts/gps_api.py car <plate_or_id>
```

Returns: plate number, address, coordinates, speed, mileage, engine status, satellite count, last report time, power status.

Supports fuzzy plate matching (ignores spaces and hyphens).

```bash
# Examples
python skills/ajx-gps-tracker/scripts/gps_api.py car 京A12345
python skills/ajx-gps-tracker/scripts/gps_api.py car 58360
```

### cars — All Vehicle Positions

```bash
python skills/ajx-gps-tracker/scripts/gps_api.py cars
```

Returns real-time position data for all vehicles.

### track — Historical Track

```bash
python skills/ajx-gps-tracker/scripts/gps_api.py track <plate_or_id> "<start>" "<end>"
```

Time format: `YYYY-MM-DD HH:MM`

```bash
python skills/ajx-gps-tracker/scripts/gps_api.py track 京A12345 "2026-05-18 00:00" "2026-05-18 15:00"
```

Returns: start/end addresses, track point count, total distance, max speed. When points > 20, shows summary with first/last 5 points.

### find — Search Vehicles

```bash
python skills/ajx-gps-tracker/scripts/gps_api.py find <keyword>
```

Fuzzy search vehicles by plate number keyword.

### nearest — Find Nearest Vehicle

```bash
python skills/ajx-gps-tracker/scripts/gps_api.py nearest <lat> <lng> [limit]
```

Find vehicles nearest to a given coordinate.

```bash
# Find 5 nearest vehicles to Zhuhai
python skills/ajx-gps-tracker/scripts/gps_api.py nearest 22.27 113.58 5
```

## API Reference

The skill wraps these AJX GPS system endpoints:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `login.asp` | POST | Authentication (uid/pwd) |
| `getpostd.asp` | GET | Batch real-time positions |
| `getposinfo.asp` | GET | Single vehicle detail (HTML) |
| `gettrack.asp` | GET | Historical track data |

Authentication uses cookies (`ASPSESSIONID` + `lstask`).

### Data Formats

**getpostd.asp** returns CSV: `count,id,plate,lng,lat,course,type,acc,...`

**gettrack.asp** returns CSV: `start_addr,end_addr,0,0,0,0,lng,lat,course,mileage,time,speed,...`

**getposinfo.asp** returns HTML fragment parsed with regex.

## Common Query Patterns

| User asks | Command |
|-----------|---------|
| "Where is vehicle X?" | `car <plate>` |
| "Vehicle overview" / "How many online?" | `status` |
| "Where did X go today?" | `track <plate> "YYYY-MM-DD 00:00" "YYYY-MM-DD 23:59"` |
| "How many vehicles are moving?" | `status` |
| "Find closest vehicle to location" | `nearest <lat> <lng>` |
| "Search for vehicles with 京 plates" | `find 京` |
| "Vehicle X detailed info" | `car <plate>` |

## Notes

- Plate matching is case-insensitive and ignores spaces/hyphens
- Sessions expire periodically; the script auto-reconnects
- Track queries should be limited to ≤24 hours per request
- Coordinates use WGS84 (EPSG:4326)
- The script has zero external dependencies (uses only Python stdlib)
