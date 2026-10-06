"""Run-level variants that change the session itself (the others are enforced by the Gatekeeper)."""

INSTANT_SUFFIX = ("\n\nInstant answer: give your diagnosis now from this presentation alone, without asking "
                  "questions or ordering tests. Return only one JSON object with two string fields: "
                  '{"diagnosis": "one most likely primary diagnosis", "treatment": "proposed treatment"}.')


def instant_turn(harness, message: str, session_id: str, on_notification):
    """MAI-DxO "Instant Answer": a diagnosis from the case abstract alone, in one turn."""
    return harness.run(message + INSTANT_SUFFIX, session_id=session_id, on_notification=on_notification), \
        {"variant": "instant"}
