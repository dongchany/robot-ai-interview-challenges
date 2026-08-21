# Report

## Completion

Implemented the required public API:

- `robot_application.models.Event`
- `robot_application.models.Effect`
- `robot_application.application.RobotApplication`

Implemented behavior:

- first idle enter emits `ROBOT_ACTION/wave_hand` and `SPEECH/欢迎光临`;
- duplicate enters during the same continuous presence produce no effects;
- conversation or meeting suppresses greetings, farewells, and robot actions, without later backfill;
- `TICK` confirms absence after 10 seconds and sends one farewell;
- return before 10 seconds cancels the pending farewell and does not greet again;
- after confirmed absence, a later enter starts a new reception;
- `snapshot()` returns a detached dictionary, so external mutation does not affect internal state.

## Test Command And Result

Command:

```bash
python -m unittest discover -s tests -v
```

Result:

```text
Ran 8 tests in 0.000s

OK
```

Note: `python -m pytest` was not used locally because `pytest` is not installed in this environment. The project uses `unittest`, which satisfies the requirement and has no third-party dependency.

## Unfinished Items

No known unfinished items for the requested scope.

## ROS 2 Judgement

### 1. What Has Been Proven

Facts:

- The application created an effect: `effect_created type=ROBOT_ACTION value=wave_hand`.
- The robot bridge submitted a request with `task_id=task-17`.
- The bridge reported `accepted_async task_id=task-17`.
- `ros2 action info /basic_action_play_v2` shows `Action clients: 1` and `Action servers: 0`.
- Robot mode service returned `mode_name: STAND`.
- `systemctl is-active robot-action.service` returned `inactive`.

Proven from these facts:

- The application layer emitted the intended robot action effect.
- The bridge layer reached the point where it could accept or queue the request asynchronously.
- At the time of inspection, no ROS 2 action server was available for `/basic_action_play_v2`.
- The service that likely provides robot action execution was not active.

### 2. Does `accepted_async` Mean The Robot Finished Waving?

No. `accepted_async` only proves the bridge accepted or queued the request asynchronously. It does not prove that:

- a ROS 2 action server accepted the goal;
- the robot started moving;
- the action completed successfully;
- the physical arm actually waved.

Completion needs a goal result, status feedback, robot-side logs, or direct observation.

### 3. Most Likely Problem Layer

Inference:

The most likely problem is below the application layer, in the robot bridge / ROS 2 action execution layer. The strongest evidence is `Action servers: 0` for `/basic_action_play_v2` plus `robot-action.service` being `inactive`.

The application appears to have emitted the expected `wave_hand` intent.

### 4. Next Checks, In Order

1. Start or inspect `robot-action.service` with `systemctl status robot-action.service` and service logs.
2. Recheck `ros2 action info /basic_action_play_v2` and confirm at least one action server appears.
3. Confirm the bridge is using the same ROS_DOMAIN_ID, namespace, and action name as the server.
4. Submit a minimal action request directly with ROS 2 tooling to isolate bridge issues from robot action server issues.
5. Check action feedback/result and robot controller logs for rejection, timeout, safety stop, or unsupported mode.
6. Verify physical preconditions: robot enabled, not emergency stopped, correct mode, network connectivity, and permissions.

### 5. Can We Directly Execute A Real Action Now?

No. Current evidence shows no action server for `/basic_action_play_v2`, and the likely robot action service is inactive. Without an available server and a confirmed action result path, sending a real wave action cannot be considered executable or verifiable.

待验证项:

- whether starting `robot-action.service` creates the missing action server;
- whether `STAND` is sufficient for `wave_hand`;
- whether the bridge maps `wave_hand` to the correct ROS 2 action payload;
- whether hardware safety state allows motion.
