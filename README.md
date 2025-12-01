# Game Server Monitor & Stats Tool

A Python utility for parsing game server logs and generating detailed statistics. This tool reads log files, extracts player activity data, tracks combat stats, and generates reports in multiple formats. Built server logs in mind but adaptable to other games.

## Features

- **Log parsing**: Reads server logs and extracts player logins, kills, deaths, and level progression
- **Combat tracking**: Calculates K/D ratios and tracks player performance
- **Alert system**: Flags unusual patterns (excessive deaths, low K/D ratios)
- **Multiple output formats**: Generate reports as text (console), HTML, or JSON
- **Error detection**: Automatically identifies errors and warnings in logs
- **Configurable thresholds**: Set custom alert triggers via config file

## Requirements

Python 3.6 or higher (no external dependencies needed - uses only standard library)

## Installation

Just clone or download the files. No pip installs required.

```bash
cd python
python monitor.py sample_logs/server.log
```

## Usage

Basic syntax:
```bash
python monitor.py <logfile> [format]
```

**Examples:**

```bash
# Text output to console (default)
python monitor.py sample_logs/server.log

# Generate HTML report
python monitor.py sample_logs/server.log html

# Generate JSON data
python monitor.py sample_logs/server.log json
```

## Configuration

Edit `config.ini` to customize alert thresholds:

```ini
[Alerts]
max_deaths = 10          # Alert if player dies more than this
min_kd_ratio = 0.5       # Alert if K/D ratio drops below this
```

## Log format

The tool expects log lines in this format:

```
YYYY-MM-DD HH:MM:SS [LEVEL] Message
```

Recognized patterns:
- Login: `Player [username] logged in from IP`
- Kill: `[killer] killed [victim]`
- Level up: `[player] reached level N`
- Errors: Lines containing "ERROR" or "CRITICAL"
- Warnings: Lines containing "WARNING" or "WARN"

If your server uses a different format, you'll need to adjust the regex patterns in the `_process_line()` method.

## Output examples

### Text Report (Console)
```
SERVER STATISTICS REPORT
========================================
Generated: 2025-01-15 15:30:45
Total log lines processed: 450

Player Activity:
  DragonSlayer99: 3 logins
  ShadowHunter: 2 logins
  IceQueen: 1 login

Combat Statistics (Top 10 by K/D):
  DragonSlayer99: 12K / 1D (K/D: 12.0)
  IceQueen: 10K / 2D (K/D: 5.0)
  BladeMaster: 8K / 0D (K/D: 8.0)

⚠ ALERTS:
  • Player NightBlade has 11 deaths (threshold: 10)
```

### HTML Report
Generates a styled HTML page with tables showing all stats. Good for sharing with team members or archiving.

### JSON Report
Machine-readable format containing all parsed data. Useful for feeding into other tools or dashboards.

## Use cases

This tool is handy for:
- **Server admins**: Monitor player activity and spot issues
- **Game balancing**: Identify overpowered/underpowered content by tracking kill patterns
- **Debugging**: Quickly find errors and warnings in large log files
- **Statistics**: Track player progression over time
- **Automation**: Generate regular reports via cron jobs

## Technical details

The parser uses regex patterns to extract data from unstructured log text. Stats are accumulated in a `ServerStats` class using Python's `defaultdict` for efficient counting.

Color output uses ANSI escape codes (works on modern terminals). If colors don't show up on your system, the text is still readable - you just won't see the formatting.

The tool processes logs line-by-line so it can handle very large files without loading everything into memory at once.

## Extending the tool

Want to track additional metrics? Here's where to look:

1. Add new regex patterns in `_process_line()` method
2. Store the data in the `ServerStats` class
3. Display it in `_generate_text_report()` or other report methods

Example - tracking gold transactions:
```python
# In _process_line():
gold_match = re.search(r'\[(.*?)\] earned (\d+) gold', line)
if gold_match:
    player = gold_match.group(1)
    amount = int(gold_match.group(2))
    self.stats.gold_earned[player] += amount
```

## Why Python?

Python is perfect for server-side tools and automation. This project demonstrates:
- File I/O and text processing
- Regular expressions for log parsing
- Data structure usage (dicts, lists, objects)
- Report generation in multiple formats
- Configuration file handling
- Command-line argument processing

All essential skills for game server development and maintenance work.

## Sample data

The `sample_logs/` folder contains an example server log you can use to test the tool. It has realistic data with logins, combat, level-ups, errors, and warnings.

## License

Do whatever you want with this code. Public domain.
