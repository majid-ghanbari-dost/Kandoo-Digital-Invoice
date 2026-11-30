#!/usr/bin/env python3
"""WCAG 2.x relative-luminance contrast checker for review/verification work.

ANY AGENT test hardening (PY-B, PM-36): pair reviews keep recomputing contrast
ratios by hand (Q-REVIEW-PR86, Q-REVIEW-PR98-PR94, Q-REVIEW-PR92), and PY-A's
Q-REVIEW-PR94 finding showed the recurring trap: the SOURCE hex can pass while
the RENDERED color at Opacity<1 composites below the bar. This tool computes
both, canonically:

- sRGB linearization: v <= 0.04045 ? v/12.92 : ((v+0.055)/1.055)^2.4
- relative luminance: 0.2126 R + 0.7152 G + 0.0722 B
- contrast ratio: (L_lighter + 0.05) / (L_darker + 0.05)
- opacity compositing (browser model): per-channel sRGB blend
  result = fg * a + bg * (1 - a), THEN luminance of the result.

Usage:
    python scripts/verify_contrast_pair.py 5A4630 F5E9C8
    python scripts/verify_contrast_pair.py 756348 FFFFFF --fg-opacity 0.6
    python scripts/verify_contrast_pair.py 2B1D0E FFF8E7 --min 4.5 --quiet

Exit code 0 = ratio >= --min, 1 = below, 2 = usage error. Pure math; no I/O
beyond the command line; every value it prints is synthetic-free computation.
"""
from __future__ import annotations

import argparse
import sys


def parse_hex(value: str) -> tuple[int, int, int]:
    text = value.strip().lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    if len(text) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in text):
        raise argparse.ArgumentTypeError(f"not a hex color: {value!r}")
    return int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)


def _linear(channel: int) -> float:
    v = channel / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = (_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def composite(fg: tuple[int, int, int], bg: tuple[int, int, int], alpha: float) -> tuple[int, int, int]:
    """Browser-style source-over blend in sRGB space (rounded to ints, like rendered output)."""
    if not 0.0 <= alpha <= 1.0:
        raise ValueError(f"alpha must be in [0, 1], got {alpha}")
    blended = tuple(round(fg[i] * alpha + bg[i] * (1.0 - alpha)) for i in range(3))
    return blended  # type: ignore[return-value]


def contrast(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    la, lb = luminance(fg), luminance(bg)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WCAG contrast ratio of two colors (optional opacity compositing).")
    parser.add_argument("foreground", type=parse_hex, help="foreground hex, e.g. 5A4630 or #5A4630")
    parser.add_argument("background", type=parse_hex, help="background hex")
    parser.add_argument("--fg-opacity", type=float, default=1.0, metavar="A",
                        help="composite the foreground over the background at this opacity first (browser model)")
    parser.add_argument("--min", type=float, default=4.5, metavar="R",
                        help="minimum ratio to pass (4.5 = WCAG AA body text; 3.0 = large text/icons)")
    parser.add_argument("--quiet", action="store_true", help="no stdout; exit code only")
    args = parser.parse_args(argv)

    if not 0.0 <= args.fg_opacity <= 1.0:
        print("error: --fg-opacity must be in [0, 1]", file=sys.stderr)
        return 2

    rendered = composite(args.foreground, args.background, args.fg_opacity) if args.fg_opacity < 1.0 else args.foreground
    ratio = contrast(rendered, args.background)
    passed = ratio >= args.min

    if not args.quiet:
        parts = [f"fg=#{args.foreground[0]:02X}{args.foreground[1]:02X}{args.foreground[2]:02X}"]
        if args.fg_opacity < 1.0:
            parts.append(f"opacity={args.fg_opacity:g}")
            parts.append(f"rendered=#{rendered[0]:02X}{rendered[1]:02X}{rendered[2]:02X}")
        parts.append(f"bg=#{args.background[0]:02X}{args.background[1]:02X}{args.background[2]:02X}")
        parts.append(f"ratio={ratio:.2f}:1")
        parts.append(f"min={args.min:g}")
        parts.append("PASS" if passed else "FAIL")
        print(" ".join(parts))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
