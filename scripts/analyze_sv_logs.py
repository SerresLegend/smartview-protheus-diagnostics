#!/usr/bin/env python3
"""
TOTVS Protheus AppServer (REST Smart View & WebApp) Log Analyzer
Handles 50MB+ cp1252 logs with trailing NUL (\x00) padding from AppServer 24.3+.

Usage:
  python analyze_sv_logs.py <log_file_1> [log_file_2 ...] [--json]
"""

import argparse
import json
import re
import sys
from pathlib import Path


def read_clean_lines(path: Path):
    raw = path.read_bytes()
    nul_count = raw.count(b"\x00")
    cleaned = raw.replace(b"\x00", b"").decode("cp1252", errors="replace")
    return cleaned.splitlines(), len(raw), nul_count


def parse_log(path: Path):
    lines, size_bytes, nul_count = read_clean_lines(path)
    result = {
        "file": str(path),
        "size_kb": round(size_bytes / 1024, 1),
        "nul_padding_kb": round(nul_count / 1024, 1),
        "line_count": len(lines),
        "starts": [],
        "thread_errors": [],
        "rest_errors": [],
        "comm_errors": [],
        "port_collisions": [],
        "memory_summary": None,
        "environment_info": {},
    }

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]

        # Service starts / restarts
        if "Starting (" in line or "Totvs Application Server is running" in line:
            result["starts"].append({"line": i + 1, "text": line.strip()[:200]})

        # APPMON / HTTP port 10048 collisions
        if "(10048)" in line or "Error: 10048" in line:
            result["port_collisions"].append({"line": i + 1, "text": line.strip()[:220]})

        # TLPPREST errors (e.g., Fail to write response Error -100)
        if "[TLPPREST][ERROR]" in line:
            result["rest_errors"].append({"line": i + 1, "text": line.strip()[:260]})

        # Client socket / sync errors
        if "tConnnErrorException" in line:
            result["comm_errors"].append({"line": i + 1, "text": line.strip()[:240]})

        # THREAD ERROR blocks (deduplicate back-to-back identical dumps on same second/thread)
        if line.lstrip().startswith("THREAD ERROR"):
            header = line.strip()
            msg = lines[i + 1].strip() if i + 1 < n else ""
            stack = []
            env = {}
            username = None
            sql_hint = None

            # Scan ahead up to 160 lines for stack, env, user, SQL
            j = i + 1
            limit = min(n, i + 180)
            while j < limit:
                lj = lines[j].strip()
                if j > i + 1 and lj.startswith("THREAD ERROR"):
                    break
                if lj.startswith("Called from "):
                    stack.append(lj)
                elif lj.startswith("[TOTVS "):
                    m = re.match(r"\[TOTVS ([^:]+):([^\]]*)\]", lj)
                    if m:
                        k, v = m.group(1).strip(), m.group(2).strip()
                        if k in (
                            "Environment",
                            "Server Version",
                            "DBAccess DB",
                            "DBAccess Build",
                            "Framework Version",
                            "Framework Date",
                            "RPO Release",
                            "License Server Version",
                            "Environment RegionalLanguage",
                            "Environment RPOLanguage",
                        ):
                            env[k] = v
                            result["environment_info"][k] = v
                elif "CUSERNAME(C)" in lj and not username:
                    m_u = re.search(r"CUSERNAME\(C\)\s*:(\S+)", lj)
                    if m_u:
                        username = m_u.group(1)
                elif ("Invalid object name" in lj or "SQL Server Error" in lj) and not sql_hint:
                    sql_hint = lj[:240]
                j += 1

            # Extract source file & line from msg
            src_match = re.search(r"\(([^)]+\.(?:TLPP|PRW|PRX))\)[^\n]*line\s*:\s*(\d+)", msg, re.I)
            entry = {
                "line": i + 1,
                "header": header[:200],
                "error": msg[:280],
                "source_file": src_match.group(1) if src_match else None,
                "source_line": src_match.group(2) if src_match else None,
                "user": username,
                "sql_hint": sql_hint,
                "stack": stack[:10],
                "env": env,
            }
            # Avoid duplicate identical dump printed twice for same thread+timestamp+error
            if not result["thread_errors"] or (
                result["thread_errors"][-1]["header"] != entry["header"]
                or result["thread_errors"][-1]["error"] != entry["error"]
            ):
                result["thread_errors"].append(entry)

        # Latest OS/APP Memory Summary
        if "Physical memory ." in line:
            mem = {"line": i + 1, "physical": line.strip()}
            for k in range(1, 20):
                if i + k < n:
                    lk = lines[i + k].strip()
                    if lk.startswith("Virtual memory"):
                        mem["virtual"] = lk
                    elif "Total Resident Memory" in lk:
                        mem["app_resident"] = lk
            result["memory_summary"] = mem

        i += 1

    return result


def print_human(report):
    print("=" * 78)
    print(f"FILE: {report['file']}")
    print(
        f"SIZE: {report['size_kb']} KB (NUL padding: {report['nul_padding_kb']} KB) | "
        f"LINES: {report['line_count']}"
    )
    if report["environment_info"]:
        env_str = " | ".join(f"{k}={v}" for k, v in report["environment_info"].items())
        print(f"ENV:  {env_str}")
    if report["memory_summary"]:
        m = report["memory_summary"]
        print(f"MEM (L{m['line']}): {m.get('physical', '')}")
        if m.get("app_resident"):
            print(f"      {m['app_resident']}")

    print(
        f"COUNTS: starts={len(report['starts'])} | thread_errors={len(report['thread_errors'])} | "
        f"rest_errors={len(report['rest_errors'])} | comm_errors={len(report['comm_errors'])} | "
        f"port_10048={len(report['port_collisions'])}"
    )

    if report["thread_errors"]:
        print("\n--- THREAD ERRORS ---")
        for idx, te in enumerate(report["thread_errors"], 1):
            print(f"[{idx}] L{te['line']} | User: {te['user'] or 'N/A'} | {te['header']}")
            print(f"    Error:  {te['error']}")
            if te["source_file"]:
                print(f"    Source: {te['source_file']} (line {te['source_line']})")
            if te["sql_hint"]:
                print(f"    SQL:    {te['sql_hint']}")
            for sf in te["stack"][:6]:
                print(f"      {sf}")

    if report["rest_errors"]:
        print("\n--- TLPPREST ERRORS (last 10) ---")
        for e in report["rest_errors"][-10:]:
            print(f"  L{e['line']}: {e['text']}")

    if report["comm_errors"]:
        print("\n--- CLIENT COMM ERRORS (last 10) ---")
        for e in report["comm_errors"][-10:]:
            print(f"  L{e['line']}: {e['text']}")

    if report["port_collisions"]:
        print("\n--- PORT 10048 COLLISIONS (first 5) ---")
        for e in report["port_collisions"][:5]:
            print(f"  L{e['line']}: {e['text']}")


def main():
    parser = argparse.ArgumentParser(description="Analyze TOTVS Protheus Smart View REST & WebApp logs.")
    parser.add_argument("logs", nargs="+", help="One or more console_*.log file paths")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args()

    reports = []
    for log_arg in args.logs:
        p = Path(log_arg)
        if not p.exists():
            print(f"ERROR: File not found: {p}", file=sys.stderr)
            sys.exit(1)
        reports.append(parse_log(p))

    if args.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    else:
        for rep in reports:
            print_human(rep)


if __name__ == "__main__":
    main()
