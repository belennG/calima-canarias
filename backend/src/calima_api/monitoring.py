"""Error reporting to Sentry, shared by the API and the ingestion CLI.

Errors only: no tracing, profiling or logs (see docs/decisions.md). Nothing is sent
unless SENTRY_DSN is set, so tests and local runs without it stay silent. The SDK reads
SENTRY_DSN and SENTRY_RELEASE from the environment by itself.
"""

import os
from typing import Any

import sentry_sdk

# Header, cookie and query-string names that can carry a visitor's IP address. The API
# runs behind Caddy, which passes each visitor's IP on in X-Forwarded-For, so turning
# off user_info alone would still send it. Terms from Sentry's own guidance:
# https://docs.sentry.io/platforms/python/data-management/data-collected/
IP_ADDRESS_TERMS = ["forwarded", "-ip", "remote-", "via", "-user"]

# The site has no accounts, so no error report needs to know who the visitor was.
DATA_COLLECTION = {
    "user_info": False,
    "http_headers": {"request": {"mode": "denylist", "terms": IP_ADDRESS_TERMS}},
    "url_query_params": {"mode": "denylist", "terms": IP_ADDRESS_TERMS},
    "cookies": {"mode": "off"},
    # Off: Sentry's denylist hides a variable called `password`, but not a password
    # inside a connection string or a dict, which is how the database driver holds it
    # while connecting. The stack trace and its source lines still show where it failed.
    "stack_frame_variables": False,
}


def init_sentry(**options: Any) -> bool:
    """Starts error reporting when SENTRY_DSN is set. Returns whether it started.

    `options` go straight to sentry_sdk.init; tests use it to pass a transport that
    keeps events in memory instead of sending them.
    """
    if not os.environ.get("SENTRY_DSN"):
        return False
    sentry_sdk.init(
        # The SDK's own default is "production". Production must say so explicitly
        # (docker-compose.prod.yml), so a run on a laptop is never mistaken for it.
        environment=os.environ.get("SENTRY_ENVIRONMENT", "development"),
        data_collection=DATA_COLLECTION,
        **options,
    )
    return True
