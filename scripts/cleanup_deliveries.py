#!/usr/bin/env python3
"""Cleanup historical codex-shengtu final delivery directories."""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def directory_time(path: Path) -> datetime:
    manifest = path / "manifest.json"
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            parsed = parse_time(data.get("created_at"))
            if parsed:
                return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except (OSError, json.JSONDecodeError):
            pass
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)


def cleanup_once(
    cwd: Path,
    retention_days: int,
    current_run_id: str | None,
    dry_run: bool,
) -> dict:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=retention_days)
    bases = [cwd / "outputs", cwd / ".codex-outputs"]
    deleted: list[str] = []
    skipped: list[str] = []

    for base in bases:
        if not base.exists():
            continue
        for path in sorted(base.glob("codex-shengtu-*")):
            if not path.is_dir():
                continue
            run_id = path.name.removeprefix("codex-shengtu-")
            if current_run_id and run_id == current_run_id:
                skipped.append(str(path))
                continue
            if directory_time(path) > cutoff:
                skipped.append(str(path))
                continue
            deleted.append(str(path))
            if not dry_run:
                shutil.rmtree(path)

    return {
        "cwd": str(cwd),
        "retention_days": retention_days,
        "cutoff": cutoff.isoformat(),
        "deleted": deleted,
        "skipped": skipped,
        "dry_run": dry_run,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cwd", required=True, type=Path)
    parser.add_argument("--retention-days", type=int, default=7)
    parser.add_argument("--current-run-id")
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    state_dir = args.state_dir or Path(__file__).resolve().parents[1] / ".state"
    state_dir.mkdir(parents=True, exist_ok=True)
    state_file = state_dir / "final-delivery-cleanup.json"
    now = datetime.now(timezone.utc)

    if not args.force and state_file.exists():
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
            last_run = parse_time(state.get("last_run_at"))
        except (OSError, json.JSONDecodeError):
            last_run = None
        if last_run and now - last_run < timedelta(days=args.retention_days):
            print(json.dumps({"status": "skipped", "last_run_at": last_run.isoformat()}, ensure_ascii=False))
            return 0

    result = cleanup_once(
        cwd=args.cwd.resolve(),
        retention_days=args.retention_days,
        current_run_id=args.current_run_id,
        dry_run=args.dry_run,
    )
    result["status"] = "completed"
    result["ran_at"] = now.isoformat()

    if not args.dry_run:
        state_file.write_text(
            json.dumps({"last_run_at": now.isoformat(), "last_result": result}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
