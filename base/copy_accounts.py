"""Accounts created on the Docker copy, which the live app doesn't have.

They get user ids from COPY_USER_ID_START up, so the live data sync can tell
them apart from the mirrored live accounts and never deletes or changes them.
"""
from django.contrib.auth.models import User
from django.db import connection

COPY_USER_ID_START = 1_000_000


def reserve_copy_user_ids():
    """Make MySQL give new users ids from COPY_USER_ID_START up.

    MySQL never lowers the counter below the highest id in use, so this is safe
    to run on every start. Does nothing on SQLite (the live app and laptops).
    """
    if connection.vendor != 'mysql':
        return False
    with connection.cursor() as cur:
        cur.execute(f'ALTER TABLE {connection.ops.quote_name(User._meta.db_table)} '
                    f'AUTO_INCREMENT = {COPY_USER_ID_START}')
    return True
