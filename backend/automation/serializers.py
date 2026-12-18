from rest_framework import serializers
from .models import (
    DataCollectionRun,
    DataSource,
    PlanHistory,
    VerificationLog,
)


class DataSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataSource
        fields = [
            "id",
            "name",
            "slug",
            "adapter_key",
            "source_type",
            "base_url",
            "is_enabled",
            "update_frequency_hours",
            "last_run_at",
            "last_success_at",
            "next_run_at",
            "status",
            "notes",
        ]


class DataCollectionRunSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)

    class Meta:
        model = DataCollectionRun
        fields = [
            "id",
            "source",
            "source_name",
            "triggered_by",
            "started_at",
            "finished_at",
            "status",
            "records_fetched",
            "records_added",
            "records_updated",
            "records_flagged",
            "error_message",
            "report",
        ]


class VerificationLogSerializer(serializers.ModelSerializer):
    reviewer_email = serializers.EmailField(source="reviewer.email", read_only=True)

    class Meta:
        model = VerificationLog
        fields = [
            "id",
            "target_type",
            "target_id",
            "target_label",
            "status",
            "diff_payload",
            "reviewer_email",
            "notes",
            "created_at",
            "reviewed_at",
        ]


class PlanHistorySerializer(serializers.ModelSerializer):
    plan_name = serializers.CharField(source="plan.name", read_only=True)

    class Meta:
        model = PlanHistory
        fields = [
            "id",
            "plan",
            "plan_name",
            "version",
            "snapshot",
            "change_summary",
            "changed_by",
            "created_at",
        ]
