from django.core.management.base import BaseCommand

from base.copy_accounts import COPY_USER_ID_START, reserve_copy_user_ids


class Command(BaseCommand):
    help = 'New users get ids from COPY_USER_ID_START up, so the live data sync leaves them alone.'

    def handle(self, *args, **options):
        if reserve_copy_user_ids():
            self.stdout.write(f'Accounts created on this copy get ids from {COPY_USER_ID_START:,} up.')
