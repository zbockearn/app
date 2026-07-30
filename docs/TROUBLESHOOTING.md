# Troubleshooting Guide

## No GPU detected

The studio continues in CPU-safe mode, but generation performance depends on the official CosyVoice backend and installed Torch build.

## Model missing

Run `python launch.py --debug` to repair the official repository and model cache.

## Corrupted cache

The smart cache invalidates checksum mismatches automatically. Remove `cache/` only when a full clean bootstrap is desired.

## Generation failure

The UI returns friendly errors and preserves user progress. Review `logs/error.log`, `logs/generation.log`, and `logs/crash.log`.
