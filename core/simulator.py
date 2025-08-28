def run_sim_tests(client, test_name: str, dry_run: bool = True) -> dict:
    # Wire real Graph tests later; safe dry-run stub for now
    if test_name == "Mailbox Auto-Forward Rule":
        return {"test": test_name, "dry_run": dry_run, "expected_detection": "Mailbox rule created", "status": "simulated"}
    if test_name == "Impossible Travel Sign-in":
        return {"test": test_name, "dry_run": dry_run, "expected_detection": "Atypical travel sign-in", "status": "simulated"}
    if test_name == "Excessive Consent Grants":
        return {"test": test_name, "dry_run": dry_run, "expected_detection": "Suspicious app consent", "status": "simulated"}
    return {"error":"unknown test"}
