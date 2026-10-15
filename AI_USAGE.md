# AI Usage

## Tool

Used ChatGPT / Codex as an AI coding assistant.

## Help Provided

- Interpreted the requirements document.
- Designed a small event-driven state machine.
- Implemented the public API and tests.
- Drafted architecture and troubleshooting documentation.

## Human Verification Path

The implementation is verifiable by reading:

- `robot_application/application.py` for state transitions;
- `tests/test_robot_application.py` for required behavior;
- `ARCHITECTURE.md` for module boundaries;
- `REPORT.md` for the ROS 2 reasoning.

The executable validation command is:

```bash
python -m unittest discover -s tests -v
```

Current local result: all 8 tests passed.
