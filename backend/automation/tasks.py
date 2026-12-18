from celery import shared_task
from .pipeline import run_all_enabled_sources


@shared_task(name="automation.tasks.run_daily_data_pipeline")
def run_daily_data_pipeline():
    runs = run_all_enabled_sources(triggered_by="celery_beat")
    return [
        {
            "source": r.source.slug,
            "status": r.status,
            "added": r.records_added,
            "updated": r.records_updated,
            "flagged": r.records_flagged,
        }
        for r in runs
    ]
