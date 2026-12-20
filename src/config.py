"""Configuration loaded from environment variables.

Real values live in a local .env file (git-ignored). See .env.example
for the list of variable names. Never hard-code credentials here.
"""

import os


def get_setting(name: str, default: str = "") -> str:
    """Return an environment setting, or a default if it is not set."""
    return os.environ.get(name, default)
