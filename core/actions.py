ACTIONS = [
    "Reset user password",
    "Block user sign-in",
    "Remove mailbox rule",
    "Block sender domain"
]

def list_quick_actions():
    return ACTIONS

def perform_action(client, action: str, user: str, extra: str = "") -> dict:
    if not user:
        return {"ok": False, "error": "user required"}
    # TODO: implement real Graph calls; this is an auditable stub
    return {"ok": True, "action": action, "user": user, "extra": extra, "note": "Stubbed action. Implement Graph integration."}
