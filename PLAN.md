# Plan

## Goal

Implement a simplified robot greeting application that follows the documented event rules, keeps hardware dependencies outside business logic, and provides executable tests plus written explanations.

## Steps

1. Define the required public dataclasses and application import paths.
2. Implement a small state machine for presence, greeting deduplication, delayed farewell, and conversation/meeting suppression.
3. Add tests for the required timeline and each listed edge case.
4. Document architecture boundaries and state ownership.
5. Answer the ROS 2 troubleshooting questions with facts, inferences, and pending checks separated.
6. Record AI usage and verification steps.

## Validation

Run:

```bash
python -m unittest discover -s tests -v
```

Expected result: all tests pass.
