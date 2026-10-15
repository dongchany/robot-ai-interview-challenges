# Architecture

## Module Graph

```mermaid
flowchart TD
    Tests[tests/] --> App[robot_application.application]
    App --> Models[robot_application.models]
    FutureBridge[future ROS 2 / SDK bridge] --> App
    FutureBridge --> Hardware[robot / camera / action service]
```

Dependency direction is inward: adapters call the application, and the application only returns domain effects. The business module does not import ROS 2, camera SDKs, robot SDKs, or network clients.

## Modules

- `robot_application.models`
  - Owns the public `Event` and `Effect` dataclasses required by the task.
  - Does not own business state or side effects.
- `robot_application.application`
  - Owns the reception state machine and converts one input event into newly created effects.
  - Does not execute robot actions, speak text, call ROS 2, read cameras, or schedule timers.
- `tests`
  - Verifies the public API and documented business rules.

## State Ownership

- Person state is owned by `RobotApplication`.
  - `present`: whether the person is currently considered present.
  - `greeted_in_current_visit`: whether the current continuous visit has already produced or suppressed a greeting.
  - `left_at`: timestamp of the latest unconfirmed leave.
  - `farewell_sent`: whether that leave has already been processed.
- Conversation and meeting state are owned by `RobotApplication` through an interaction state object.
- Timing is owned by the caller and represented by event timestamps. `RobotApplication` only compares `TICK.timestamp` with `left_at`.
- Deduplication is owned by the person state:
  - duplicate enters while present produce no effect;
  - short absence returns clear `left_at` and continue the same reception;
  - a confirmed absence closes the visit so the next enter can greet again.

## Extension Plan

- VIP support: add a `GreetingPolicy` that receives person metadata and returns speech/action effects. Person identity lookup should live in an adapter or profile service, not inside the state machine.
- RAG support: add a `ConversationContentProvider` that prepares welcome text or answers. The application can emit an intent such as `SPEECH`, while retrieval and model calls remain outside the core reception state.
- ROS 2 navigation/actions: add a bridge layer that translates `Effect("ROBOT_ACTION", "wave_hand", ...)` into ROS 2 action/service requests and reports execution status separately. The application should continue to create desired effects only, not block on hardware completion.
- More rules: split event handling into small policy classes if rules grow, for example `GreetingPolicy`, `FarewellPolicy`, and `SuppressionPolicy`. Keep `RobotApplication` as the coordinator rather than a large class that knows every integration detail.
