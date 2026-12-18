from datetime import timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from recommendations.models import Recommendation
from telecom.models import Operator, TelecomPlan
from .adapters import ADAPTER_REGISTRY, SourceConfigurationError, SourceFetchError
from .models import DataCollectionRun, DataSource, PlanHistory, VerificationLog

User = get_user_model()


def _normalise_plan_record(raw: Dict[str, Any]) -> Dict[str, Any]:
    try:
        price = Decimal(str(raw["price"]))
        validity_days = int(raw["validity_days"])
    except (KeyError, ValueError, InvalidOperation) as exc:
        raise ValueError(f"Invalid price or validity_days: {exc}") from exc

    if price <= 0 or validity_days <= 0:
        raise ValueError("Price and validity_days must be positive.")

    daily_data = raw.get("daily_data_gb")
    total_data = raw.get("total_data_gb")
    return {
        "operator_slug": str(raw.get("operator_slug", "")).lower().strip(),
        "plan_code": str(raw["plan_code"]).strip(),
        "name": str(raw.get("name", f"Plan ₹{price}")).strip(),
        "connection_type": raw.get("connection_type", "prepaid"),
        "price": price,
        "validity_days": validity_days,
        "daily_data_gb": Decimal(str(daily_data)) if daily_data not in (None, "") else None,
        "total_data_gb": Decimal(str(total_data)) if total_data not in (None, "") else None,
        "supports_5g": str(raw.get("supports_5g", "false")).lower() in ("true", "1", "yes"),
        "calling_details": raw.get("calling_details", "Unlimited Local, STD & Roaming"),
        "sms_details": raw.get("sms_details", "100 SMS/day"),
        "ott_summary": raw.get("ott_summary", ""),
        "source_url": raw.get("source_url", ""),
        "source_type": raw.get("source_type", TelecomPlan.SourceType.PARTNER_API),
        "is_demonstration_data": str(raw.get("is_demonstration_data", "false")).lower() in ("true", "1", "yes"),
    }


def _notify_admins(title: str, message: str):
    admins = User.objects.filter(role="admin", is_active=True)
    Notification.objects.bulk_create(
        [
            Notification(
                user=admin,
                notification_type=Notification.Type.SOURCE_ISSUE,
                title=title,
                message=message,
            )
            for admin in admins
        ]
    )


def run_source_pipeline(
    source: DataSource,
    triggered_by: str = "scheduler",
    payload: Optional[Any] = None,
) -> DataCollectionRun:
    now = timezone.now()
    run = DataCollectionRun.objects.create(
        source=source,
        triggered_by=triggered_by,
        status=DataCollectionRun.RunStatus.RUNNING,
    )
    adapter = ADAPTER_REGISTRY.get(source.adapter_key)
    if not adapter:
        run.status = DataCollectionRun.RunStatus.FAILED
        run.error_message = f"No adapter registered for key '{source.adapter_key}'."
        run.finished_at = timezone.now()
        run.save()
        return run

    # Retry loop (up to 2 attempts)
    raw_records: List[Dict[str, Any]] = []
    last_err = ""
    for _ in range(2):
        try:
            raw_records = adapter.fetch_plans(payload=payload)
            last_err = ""
            break
        except SourceConfigurationError as exc:
            run.status = DataCollectionRun.RunStatus.FAILED
            run.error_message = str(exc)
            run.finished_at = timezone.now()
            run.save()
            source.status = DataSource.Status.REQUIRES_CONFIG
            source.last_run_at = now
            source.next_run_at = now + timedelta(hours=source.update_frequency_hours)
            source.save()
            return run
        except SourceFetchError as exc:
            last_err = str(exc)

    if last_err:
        run.status = DataCollectionRun.RunStatus.FAILED
        run.error_message = last_err
        run.finished_at = timezone.now()
        run.save()
        source.status = DataSource.Status.DEGRADED
        source.last_run_at = now
        source.next_run_at = now + timedelta(hours=source.update_frequency_hours)
        source.save()
        _notify_admins(
            f"Data Source Failed: {source.name}",
            f"Source {source.name} failed ({last_err}). Existing verified records were preserved.",
        )
        return run

    added = 0
    updated = 0
    flagged = 0
    errors: List[str] = []
    affected_plan_ids = []

    with transaction.atomic():
        for raw in raw_records:
            try:
                norm = _normalise_plan_record(raw)
                operator = Operator.objects.filter(slug=norm["operator_slug"]).first()
                if not operator:
                    errors.append(f"Unknown operator '{norm['operator_slug']}' for {norm['plan_code']}")
                    continue

                existing = TelecomPlan.objects.filter(
                    operator=operator, plan_code=norm["plan_code"]
                ).first()

                if not existing:
                    plan = TelecomPlan.objects.create(
                        operator=operator,
                        plan_code=norm["plan_code"],
                        name=norm["name"],
                        connection_type=norm["connection_type"],
                        price=norm["price"],
                        validity_days=norm["validity_days"],
                        daily_data_gb=norm["daily_data_gb"],
                        total_data_gb=norm["total_data_gb"],
                        supports_5g=norm["supports_5g"],
                        calling_details=norm["calling_details"],
                        sms_details=norm["sms_details"],
                        ott_summary=norm["ott_summary"],
                        source_url=norm["source_url"],
                        source_type=norm["source_type"],
                        is_demonstration_data=norm["is_demonstration_data"],
                        last_checked_at=now,
                        last_verified_at=now,
                    )
                    PlanHistory.objects.create(
                        plan=plan,
                        version=1,
                        snapshot={"price": str(plan.price), "validity_days": plan.validity_days},
                        change_summary="Added via automated pipeline",
                        source_run=run,
                    )
                    VerificationLog.objects.create(
                        target_type="TelecomPlan",
                        target_id=str(plan.id),
                        target_label=str(plan),
                        status=VerificationLog.ReviewStatus.AUTO_APPROVED,
                        diff_payload={"action": "created", "price": str(plan.price)},
                        source_run=run,
                    )
                    added += 1
                    affected_plan_ids.append(plan.id)
                else:
                    price_diff_pct = abs(float(norm["price"]) - float(existing.price)) / max(
                        float(existing.price), 1.0
                    )
                    suspicious = price_diff_pct > 0.35

                    if suspicious:
                        VerificationLog.objects.create(
                            target_type="TelecomPlan",
                            target_id=str(existing.id),
                            target_label=str(existing),
                            status=VerificationLog.ReviewStatus.PENDING_REVIEW,
                            diff_payload={
                                "old_price": str(existing.price),
                                "new_price": str(norm["price"]),
                                "old_validity": existing.validity_days,
                                "new_validity": norm["validity_days"],
                                "reason": "Price change exceeds 35% threshold",
                            },
                            source_run=run,
                        )
                        existing.last_checked_at = now
                        existing.save(update_fields=["last_checked_at"])
                        flagged += 1
                    else:
                        changed = (
                            existing.price != norm["price"]
                            or existing.validity_days != norm["validity_days"]
                            or existing.daily_data_gb != norm["daily_data_gb"]
                        )
                        if changed:
                            old_price = existing.price
                            existing.price = norm["price"]
                            existing.validity_days = norm["validity_days"]
                            existing.daily_data_gb = norm["daily_data_gb"]
                            existing.total_data_gb = norm["total_data_gb"]
                            existing.supports_5g = norm["supports_5g"]
                            existing.ott_summary = norm["ott_summary"]
                            existing.version += 1
                            existing.last_checked_at = now
                            existing.last_verified_at = now
                            existing.save()
                            PlanHistory.objects.create(
                                plan=existing,
                                version=existing.version,
                                snapshot={"price": str(existing.price), "validity_days": existing.validity_days},
                                change_summary=f"Pipeline update (₹{old_price} -> ₹{existing.price})",
                                source_run=run,
                            )
                            VerificationLog.objects.create(
                                target_type="TelecomPlan",
                                target_id=str(existing.id),
                                target_label=str(existing),
                                status=VerificationLog.ReviewStatus.AUTO_APPROVED,
                                diff_payload={"old_price": str(old_price), "new_price": str(existing.price)},
                                source_run=run,
                            )
                            updated += 1
                            affected_plan_ids.append(existing.id)
                        else:
                            existing.last_checked_at = now
                            existing.last_verified_at = now
                            existing.save(update_fields=["last_checked_at", "last_verified_at"])
            except Exception as exc:
                errors.append(str(exc))

        if affected_plan_ids:
            Recommendation.objects.filter(plan_id__in=affected_plan_ids).update(is_stale=True)

    run.records_fetched = len(raw_records)
    run.records_added = added
    run.records_updated = updated
    run.records_flagged = flagged
    run.status = (
        DataCollectionRun.RunStatus.PARTIAL
        if (flagged > 0 or errors)
        else DataCollectionRun.RunStatus.SUCCESS
    )
    run.report = {"errors": errors}
    run.finished_at = timezone.now()
    run.save()

    source.status = DataSource.Status.HEALTHY
    source.last_run_at = now
    source.last_success_at = now
    source.next_run_at = now + timedelta(hours=source.update_frequency_hours)
    source.save()
    return run


def run_all_enabled_sources(triggered_by: str = "scheduler") -> List[DataCollectionRun]:
    runs = []
    for source in DataSource.objects.filter(is_enabled=True):
        runs.append(run_source_pipeline(source, triggered_by=triggered_by))
    return runs
