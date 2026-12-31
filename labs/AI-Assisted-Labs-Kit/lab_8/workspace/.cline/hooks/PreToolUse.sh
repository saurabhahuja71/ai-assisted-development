#!/usr/bin/env bash
# Runs before every Cline tool call. The decision is made in governance/guard.py, from governance/policy.yaml.
exec python3 "$(dirname "$0")/../../governance/guard.py"
