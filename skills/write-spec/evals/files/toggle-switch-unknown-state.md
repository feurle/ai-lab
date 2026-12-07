# Spec: Toggle switch with unknown state

Status: **draft**

## Why
- `toggle_switch` sends `ON` for every state other than `ON`, including `NULL` and `UNDEF`.

## Changes
| ID | Where | Change |
|---|---|---|
| T1 | `mcp-servers/openhab-python/src/openhab_mcp/tools.py` | `toggle_switch` returns an `ERROR: ...` string and sends nothing if the state is not `ON` or `OFF`. |
| T2 | `mcp-servers/openhab-java/src/main/java/com/feurle/ai/mcp/tools/OpenHabTools.java` | Same behaviour in `toggleSwitch`. |

## Test plan
1. T1: Python test with state `NULL` returns an error and sends no command.
2. T2: Java test with state `NULL` returns an error and sends no command.

## Steps
1. Implement T1 with a test.
2. Implement T2 with a test.
