from django.core.management.base import BaseCommand
from automation.pipeline import run_all_enabled_sources


class Command(BaseCommand):
    help = "Run the daily RechargeWise data collection and verification pipeline."

    def handle(self, *args, **options):
        runs = run_all_enabled_sources(triggered_by="management_command")
        for r in runs:
            self.stdout.write(
                f"{r.source.name}: {r.status} (added={r.records_added}, updated={r.records_updated}, flagged={r.records_flagged})"
            )
