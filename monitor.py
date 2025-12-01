#!/usr/bin/env python3
import os
import sys
import re
import configparser
from datetime import datetime
from collections import defaultdict
import json

class Colors:
    """ANSI color codes for terminal output"""
    RESET = '\033[0m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    GRAY = '\033[90m'

class ServerStats:
    def __init__(self):
        self.player_kills = defaultdict(int)
        self.player_deaths = defaultdict(int)
        self.player_levels = {}
        self.login_count = defaultdict(int)
        self.errors = []
        self.warnings = []
        self.total_lines = 0

    def get_kd_ratio(self, player):
        kills = self.player_kills[player]
        deaths = self.player_deaths[player]
        if deaths == 0:
            return kills if kills > 0 else 0.0
        return round(kills / deaths, 2)

class LogParser:
    def __init__(self, config_file='config.ini'):
        self.config = configparser.ConfigParser()
        self.config.read(config_file)
        self.stats = ServerStats()

        # load thresholds from config
        self.max_deaths = int(self.config.get('Alerts', 'max_deaths', fallback='10'))
        self.min_kd_ratio = float(self.config.get('Alerts', 'min_kd_ratio', fallback='0.5'))

    def parse_log_file(self, filepath):
        """Main parsing function - reads server log and extracts info"""
        if not os.path.exists(filepath):
            print(f"{Colors.RED}Error: Log file not found: {filepath}{Colors.RESET}")
            return False

        print(f"{Colors.CYAN}Parsing log file: {filepath}{Colors.RESET}")

        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                self.stats.total_lines += 1
                self._process_line(line.strip())

        return True

    def _process_line(self, line):
        """Process individual log line and extract relevant data"""
        # player login pattern
        login_match = re.search(r'Player \[(.*?)\] logged in', line)
        if login_match:
            player = login_match.group(1)
            self.stats.login_count[player] += 1
            return

        # kill event pattern
        kill_match = re.search(r'\[(.*?)\] killed \[(.*?)\]', line)
        if kill_match:
            killer = kill_match.group(1)
            victim = kill_match.group(2)
            self.stats.player_kills[killer] += 1
            self.stats.player_deaths[victim] += 1
            return

        # level up pattern
        level_match = re.search(r'\[(.*?)\] reached level (\d+)', line)
        if level_match:
            player = level_match.group(1)
            level = int(level_match.group(2))
            # keep highest level seen
            if player not in self.stats.player_levels or level > self.stats.player_levels[player]:
                self.stats.player_levels[player] = level
            return

        # error detection
        if 'ERROR' in line or 'CRITICAL' in line:
            self.stats.errors.append(line)
            return

        # warning detection
        if 'WARNING' in line or 'WARN' in line:
            self.stats.warnings.append(line)
            return

    def generate_report(self, output_format='text'):
        """Generate statistics report in specified format"""
        if output_format == 'text':
            self._generate_text_report()
        elif output_format == 'html':
            self._generate_html_report()
        elif output_format == 'json':
            self._generate_json_report()
        else:
            print(f"{Colors.RED}Unknown format: {output_format}{Colors.RESET}")

    def _generate_text_report(self):
        """Generate text-based report to console"""
        print(f"\n{Colors.MAGENTA}{'='*60}")
        print("SERVER STATISTICS REPORT")
        print(f"{'='*60}{Colors.RESET}")
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total log lines processed: {self.stats.total_lines}\n")

        # player activity section
        if self.stats.login_count:
            print(f"{Colors.YELLOW}Player Activity:{Colors.RESET}")
            for player, count in sorted(self.stats.login_count.items(),
                                       key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {player}: {count} logins")
            print()

        # combat statistics
        if self.stats.player_kills:
            print(f"{Colors.YELLOW}Combat Statistics (Top 10 by K/D):{Colors.RESET}")
            players_kd = []
            for player in set(list(self.stats.player_kills.keys()) +
                            list(self.stats.player_deaths.keys())):
                kd = self.stats.get_kd_ratio(player)
                players_kd.append((player,
                                  self.stats.player_kills[player],
                                  self.stats.player_deaths[player],
                                  kd))

            players_kd.sort(key=lambda x: x[3], reverse=True)

            for player, kills, deaths, kd in players_kd[:10]:
                print(f"  {player}: {kills}K / {deaths}D (K/D: {kd})")
            print()

        # level progression
        if self.stats.player_levels:
            print(f"{Colors.YELLOW}Level Progression (Top 10):{Colors.RESET}")
            for player, level in sorted(self.stats.player_levels.items(),
                                       key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {player}: Level {level}")
            print()

        # alerts section
        self._show_alerts()

        # errors and warnings
        if self.stats.errors:
            print(f"{Colors.RED}Errors found: {len(self.stats.errors)}{Colors.RESET}")
            for err in self.stats.errors[:5]:
                print(f"  {Colors.GRAY}{err[:80]}...{Colors.RESET}")
            if len(self.stats.errors) > 5:
                print(f"  ... and {len(self.stats.errors) - 5} more")
            print()

        if self.stats.warnings:
            print(f"{Colors.YELLOW}Warnings found: {len(self.stats.warnings)}{Colors.RESET}")
            print(f"  (Use verbose mode to see details)\n")

    def _show_alerts(self):
        """Check thresholds and show alerts"""
        alerts = []

        # check death counts
        for player, deaths in self.stats.player_deaths.items():
            if deaths >= self.max_deaths:
                alerts.append(f"Player {player} has {deaths} deaths (threshold: {self.max_deaths})")

        # check K/D ratios
        for player in self.stats.player_kills.keys():
            kd = self.stats.get_kd_ratio(player)
            if kd > 0 and kd < self.min_kd_ratio:
                alerts.append(f"Player {player} has low K/D ratio: {kd} (threshold: {self.min_kd_ratio})")

        if alerts:
            print(f"{Colors.RED}⚠ ALERTS:{Colors.RESET}")
            for alert in alerts:
                print(f"  • {alert}")
            print()

    def _generate_html_report(self):
        """Generate HTML report file"""
        filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"

        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>Server Stats Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #1e1e1e; color: #d4d4d4; }}
        h1 {{ color: #569cd6; border-bottom: 2px solid #569cd6; }}
        h2 {{ color: #4ec9b0; margin-top: 30px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th {{ background: #2d2d30; padding: 10px; text-align: left; border: 1px solid #3e3e42; }}
        td {{ padding: 8px; border: 1px solid #3e3e42; }}
        .alert {{ background: #5a1d1d; padding: 10px; margin: 10px 0; border-left: 4px solid #f44336; }}
        .info {{ color: #888; font-size: 0.9em; }}
    </style>
</head>
<body>
    <h1>Server Statistics Report</h1>
    <p class="info">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    <p class="info">Total lines processed: {self.stats.total_lines}</p>
"""

        # add player activity table
        if self.stats.login_count:
            html_content += "<h2>Player Activity</h2><table><tr><th>Player</th><th>Logins</th></tr>"
            for player, count in sorted(self.stats.login_count.items(),
                                       key=lambda x: x[1], reverse=True)[:15]:
                html_content += f"<tr><td>{player}</td><td>{count}</td></tr>"
            html_content += "</table>"

        # add combat stats
        if self.stats.player_kills:
            html_content += "<h2>Combat Statistics</h2><table>"
            html_content += "<tr><th>Player</th><th>Kills</th><th>Deaths</th><th>K/D Ratio</th></tr>"

            players_kd = []
            for player in set(list(self.stats.player_kills.keys()) +
                            list(self.stats.player_deaths.keys())):
                kd = self.stats.get_kd_ratio(player)
                players_kd.append((player,
                                  self.stats.player_kills[player],
                                  self.stats.player_deaths[player],
                                  kd))

            players_kd.sort(key=lambda x: x[3], reverse=True)

            for player, kills, deaths, kd in players_kd[:15]:
                html_content += f"<tr><td>{player}</td><td>{kills}</td><td>{deaths}</td><td>{kd}</td></tr>"
            html_content += "</table>"

        html_content += "</body></html>"

        with open(filename, 'w') as f:
            f.write(html_content)

        print(f"{Colors.GREEN}HTML report saved: {filename}{Colors.RESET}")

    def _generate_json_report(self):
        """Generate JSON report file"""
        filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        data = {
            'timestamp': datetime.now().isoformat(),
            'total_lines': self.stats.total_lines,
            'player_activity': dict(self.stats.login_count),
            'player_kills': dict(self.stats.player_kills),
            'player_deaths': dict(self.stats.player_deaths),
            'player_levels': self.stats.player_levels,
            'error_count': len(self.stats.errors),
            'warning_count': len(self.stats.warnings)
        }

        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"{Colors.GREEN}JSON report saved: {filename}{Colors.RESET}")

def main():
    print(f"{Colors.CYAN}╔═══════════════════════════════════════╗")
    print("║  Game Server Monitor & Stats Tool   ║")
    print(f"╚═══════════════════════════════════════╝{Colors.RESET}\n")

    if len(sys.argv) < 2:
        print(f"{Colors.YELLOW}Usage: python monitor.py <logfile> [format]{Colors.RESET}")
        print(f"\nFormats: text (default), html, json")
        print(f"\nExample:")
        print(f"  python monitor.py sample_logs/server.log")
        print(f"  python monitor.py sample_logs/server.log html")
        return

    log_file = sys.argv[1]
    output_format = sys.argv[2] if len(sys.argv) > 2 else 'text'

    parser = LogParser()

    if parser.parse_log_file(log_file):
        parser.generate_report(output_format)
    else:
        sys.exit(1)

if __name__ == '__main__':
    main()
