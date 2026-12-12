#!/usr/bin/env python3
"""Reconcile completed raw deliveries via the existing limited IoT role."""

import json

from run import postgres

if __name__ == "__main__":
    result = postgres("""
        BEGIN;
        SET LOCAL lock_timeout='3s';
        SET LOCAL statement_timeout='20s';
        SET SESSION AUTHORIZATION casa_iot_runtime;
        SELECT iot_raw.reconcile_tapo_history_means();
        COMMIT;
    """)
    print(json.dumps({"inserted_means": int(result)}))
