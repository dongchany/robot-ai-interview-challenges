"""Internal constants for the reception application.

The public API is defined in ``models.py`` and ``application.py``.  These
constants keep protocol strings and internal state labels in one place; they
contain no mutable state or I/O.
"""

# Input event types
EVENT_PERSON_ENTERED = "PERSON_ENTERED"
EVENT_PERSON_LEFT = "PERSON_LEFT"
EVENT_CONVERSATION_STARTED = "CONVERSATION_STARTED"
EVENT_CONVERSATION_ENDED = "CONVERSATION_ENDED"
EVENT_MEETING_STARTED = "MEETING_STARTED"
EVENT_MEETING_ENDED = "MEETING_ENDED"
EVENT_TICK = "TICK"

# Effect types / values
EFFECT_TYPE_ROBOT_ACTION = "ROBOT_ACTION"
EFFECT_TYPE_SPEECH = "SPEECH"
WAVE_HAND = "wave_hand"
WELCOME_SPEECH = "欢迎光临"

# The prompt does not specify a concrete farewell Effect encoding.  This
# implementation uses one speech Effect and documents the assumption in
# REPORT.md.
FAREWELL_SPEECH = "欢迎下次光临"

# Human-readable Effect reasons.  The prompt fixes the field, not its values.
REASON_PERSON_ENTERED = "person_entered"
REASON_PERSON_LEFT_TIMEOUT = "person_left_timeout"

# Reception lifecycle states
STATE_IDLE = "IDLE"
STATE_PRESENT = "PRESENT"
STATE_LEFT_PENDING = "LEFT_PENDING"

# snapshot() keys
SNAP_RECEPTION_STATE = "reception_state"
SNAP_LEFT_AT = "left_at"
SNAP_CONVERSATION_ACTIVE = "conversation_active"
SNAP_MEETING_ACTIVE = "meeting_active"
