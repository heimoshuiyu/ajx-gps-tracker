# ajx-gps-tracker

A [skills.sh](https://skills.sh) skill for querying the AJX (安捷星) GPS vehicle tracking system ([cn126.net](http://gps.cn126.net)).

AI agents can use this skill to look up real-time vehicle positions, addresses, status, and historical tracks by license plate number.

## Install

```bash
npx skills add hmsy/ajx-gps-tracker
```

## Features

- **Real-time tracking** — Get current position, address, speed, and status of any vehicle
- **Fleet overview** — See all vehicles with online/offline/moving/parked counts
- **Historical tracks** — Query where a vehicle went during a time period
- **Fuzzy plate search** — Find vehicles by partial plate number
- **Nearest vehicle** — Find the closest vehicle to any coordinate
- **Zero dependencies** — Pure Python stdlib, no pip install needed
- **Multi-agent support** — Works with Claude Code, OpenCode, Cursor, Codex, and 50+ other agents

## Configuration

Set your AJX GPS credentials via environment variables:

```bash
export AJX_GPS_USER="your_username"
export AJX_GPS_PASS="your_password"
```

Or create a `.env` file in the scripts directory.

## Usage Examples

After installing, your AI agent can answer questions like:

- "Where is vehicle 京A12345 right now?"
- "How many vehicles are online?"
- "What's the closest vehicle to Zhuhai?"
- "Where did 京F88006 go this morning?"

## License

MIT
