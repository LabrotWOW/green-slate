"""Offline preview of the Green Slate palette using the default theme dump."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "green_slate"))

import colors  # noqa: E402
import rules  # noqa: E402
import transform  # noqa: E402


def parse_flat(path: Path) -> dict:
    base = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" not in line:
            continue
        key, raw = line.split("=", 1)
        parts = [p.strip() for p in raw.split(",")]
        try:
            nums = tuple(float(p) for p in parts)
        except ValueError:
            continue
        if len(nums) in (3, 4):
            base[key.strip()] = nums
    return base


def lab(col):
    return colors.rgb_to_oklab(col[:3])


def main() -> int:
    base = parse_flat(ROOT / "tools" / "theme_flat.txt")
    out, report = transform.build(base, intensity=1.0, hue=rules.TARGET_HUE)

    print(f"base entries: {len(base)}  rules: {len(rules.ENTRIES)}  changed: {len(out)}")
    missing = [p for p, _, _ in rules.ENTRIES if p not in base]
    print("missing in theme:", missing or "none")

    groups = {
        "ACCENT": [p for p in out if "inner_sel" in p or p.endswith("panel_active")
                   or p.endswith("item") and ("num" in p or "progress" in p)],
        "OUTLINE_SEL": [p for p in out if p.endswith("outline_sel")],
        "PANELS": [p for p in out if p.startswith("user_interface.panel")],
        "HEADERS": [p for p in out if p.endswith(".space.header") or p.startswith("topbar") or p.startswith("statusbar")],
        "OTHER": [],
    }
    seen = set()
    for values in groups.values():
        seen.update(values)
    groups["OTHER"] = [p for p in out if p not in seen]

    print("\n--- palette (before -> after) ---")
    for name, paths in groups.items():
        print(f"\n[{name}]")
        for path in sorted(paths):
            b = base[path]
            a = out[path]
            print(f"  {path:52s} {colors.to_hex(b)} -> {colors.to_hex(a)}"
                  f"  L {lab(b)[0]:.4f}/{lab(a)[0]:.4f}")

    print("\n--- contrast ---")
    worst = []
    for row in report:
        flag = "OK " if row["ok"] else "FAIL"
        if not row["ok"]:
            worst.append(row)
        print(f"  {flag} {row['before']:5.2f} -> {row['after']:5.2f}"
              f" (need {row['required']:4.2f}, ideal {row['ideal']})"
              f"{'  *nudged' if row['adjusted'] else ''}  {row['fg']} on {row['bg']}")

    print("\nfailures:", len(worst))
    pairs = sorted(report, key=lambda r: r["after"])[:5]
    print("tightest after:", [(f"{r['after']:.2f}", r["fg"].split(".")[-2] + "." + r["fg"].split(".")[-1]) for r in pairs])

    # idempotency: build again from the result
    out2, _ = transform.build({**base, **out}, intensity=1.0, hue=rules.TARGET_HUE)
    drift = max((max(abs(x - y) for x, y in zip(out[p], out2[p])) for p in out), default=0.0)
    print(f"idempotency max channel drift: {drift:.6f}")

    # half strength sample
    half, _ = transform.build(base, intensity=0.5, hue=rules.TARGET_HUE)
    print("\n--- half strength samples ---")
    for path in ["user_interface.wcol_regular.inner_sel", "user_interface.panel_header",
                 "topbar.space.back", "user_interface.wcol_regular.outline_sel"]:
        print(f"  {path:52s} {colors.to_hex(base[path])} -> {colors.to_hex(half[path])}")

    # untouched check
    print("\nuntouched spot checks:")
    for path in rules.UNTOUCHED:
        if path in base:
            print(f"  {path}: {'unchanged' if path not in out else 'CHANGED!'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
