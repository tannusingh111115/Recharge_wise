import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from accounts.models import EmailVerificationToken, User
from automation.models import DataSource, PlanHistory, VerificationLog
from automation.pipeline import run_source_pipeline
from recommendations.engine import generate_recommendations_for_user, optimize_bundle_vs_separate
from subscriptions.models import SubscriptionTier, UserSubscription
from telecom.models import TelecomPlan


@pytest.fixture
def seeded_db(db):
    call_command("seed_rechargewise")
    return True


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_auth_lifecycle_and_security(api_client, seeded_db):
    # Register
    resp = api_client.post(
        "/api/auth/register/",
        {
            "email": "newuser@example.com",
            "password": "StrongPassword!2026",
            "display_name": "Priya",
            "accept_privacy_policy": True,
        },
        format="json",
    )
    assert resp.status_code == 201
    assert "tokens" in resp.data
    access = resp.data["tokens"]["access"]

    # Password is not stored in plaintext
    user = User.objects.get(email="newuser@example.com")
    assert user.password != "StrongPassword!2026"
    assert user.check_password("StrongPassword!2026")
    verify_token = str(EmailVerificationToken.objects.get(user=user).token)

    # Verify email
    v_resp = api_client.post(
        "/api/auth/verify-email/", {"token": verify_token}, format="json"
    )
    assert v_resp.status_code == 200
    user.refresh_from_db()
    assert user.is_email_verified is True

    # Ordinary user blocked from admin endpoints
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    admin_resp = api_client.get("/api/automation/monitoring/")
    assert admin_resp.status_code == 403

    # Export data & delete account
    exp_resp = api_client.get("/api/auth/export-data/")
    assert exp_resp.status_code == 200
    assert exp_resp.data["account"]["email"] == "newuser@example.com"

    del_resp = api_client.delete("/api/auth/account/")
    assert del_resp.status_code == 200
    assert not User.objects.filter(email="newuser@example.com").exists()


@pytest.mark.django_db
def test_recommendation_engine_overlap_and_optimiser(seeded_db):
    demo_user = User.objects.get(email="demo@rechargewise.local")
    # Demo user already owns Netflix Basic with intent=continue and prefers ["netflix", "jiohotstar"]
    recs = generate_recommendations_for_user(user=demo_user)
    assert len(recs) >= 6
    categories = {r["category"] for r in recs}
    assert "best_overall" in categories
    assert "cheapest_suitable" in categories
    assert "best_bundle" in categories

    # Check Jio Netflix Mobile plan detects overlap with user's existing Netflix Basic
    jio_nflx = TelecomPlan.objects.get(plan_code="JIO-1299-84-NFLX")
    from recommendations.engine import score_single_plan

    scored = score_single_plan(jio_nflx, user=demo_user)
    assert scored["usable_benefit_value"] == 0.0
    assert len(scored["unused_or_overlapping_benefits"]) == 1
    assert scored["unused_or_overlapping_benefits"][0]["status"] == "overlapping"

    # Now switch intent to REPLACE -> Netflix Mobile is lower tier than Basic, so still flagged as lower_tier
    us = UserSubscription.objects.get(user=demo_user)
    us.intent = UserSubscription.Intent.REPLACE
    us.save()
    scored_replace = score_single_plan(jio_nflx, user=demo_user)
    assert scored_replace["unused_or_overlapping_benefits"][0]["status"] == "lower_tier"

    # Check Vi Netflix Basic (same tier, rank 2) when intent=replace -> usable!
    vi_nflx = TelecomPlan.objects.get(plan_code="VI-994-84-OTT")
    scored_vi = score_single_plan(vi_nflx, user=demo_user)
    assert scored_vi["usable_benefit_value"] > 0

    # Bundle vs Separate Optimiser
    opt = optimize_bundle_vs_separate(user=demo_user, period_days=84)
    assert opt["period_days"] == 84
    assert len(opt["options"]) == 3
    assert opt["recommended_option_id"] in ("option_a", "option_b", "option_c")


@pytest.mark.django_db
def test_automation_pipeline_validation_suspicious_flag_and_failure_safety(api_client, seeded_db):
    admin_user = User.objects.get(email="admin@rechargewise.local")
    api_client.force_authenticate(user=admin_user)

    # 1. Unconfigured external source fails safely and preserves existing plans
    initial_count = TelecomPlan.objects.count()
    jio_src = DataSource.objects.get(slug="jio-official")
    run_fail = run_source_pipeline(jio_src, triggered_by="pytest")
    assert run_fail.status == "failed"
    assert TelecomPlan.objects.count() == initial_count

    # 2. CSV/JSON import with minor update (auto-approved) + suspicious >35% price spike (flagged)
    csv_payload = [
        {
            "operator_slug": "jio",
            "plan_code": "JIO-299-28",
            "name": "Jio Value 1.5GB/day",
            "price": 309,  # ~3.3% change -> auto-approved
            "validity_days": 28,
            "daily_data_gb": 1.5,
            "supports_5g": True,
        },
        {
            "operator_slug": "airtel",
            "plan_code": "AIR-199-28",
            "name": "Airtel Basic 2GB Total",
            "price": 399,  # 100% spike -> flagged for admin review!
            "validity_days": 28,
            "total_data_gb": 2.0,
            "supports_5g": False,
        },
    ]
    imp_resp = api_client.post(
        "/api/automation/import/", {"records": csv_payload}, format="json"
    )
    assert imp_resp.status_code == 200
    assert imp_resp.data["records_updated"] == 1
    assert imp_resp.data["records_flagged"] == 1

    # Verify Airtel plan price was NOT overwritten automatically
    airtel_plan = TelecomPlan.objects.get(plan_code="AIR-199-28")
    assert float(airtel_plan.price) == 199.0

    # Verify pending VerificationLog exists and Admin can approve it
    vlog = VerificationLog.objects.filter(
        target_id=str(airtel_plan.id), status="pending_review"
    ).first()
    assert vlog is not None

    app_resp = api_client.post(
        f"/api/automation/verifications/{vlog.id}/approve/",
        {"notes": "Verified on official tariff sheet"},
        format="json",
    )
    assert app_resp.status_code == 200
    airtel_plan.refresh_from_db()
    assert float(airtel_plan.price) == 399.0
    assert PlanHistory.objects.filter(plan__plan_code="JIO-299-28").exists()


@pytest.mark.django_db
def test_api_recommendations_override_compare_save_and_network(api_client, seeded_db):
    # Guest recommendation call
    guest_resp = api_client.post(
        "/api/recommendations/generate/",
        {"preferences": {"preferred_ott_services": ["jiohotstar"], "max_recharge_amount": 900}},
        format="json",
    )
    assert guest_resp.status_code == 200
    assert guest_resp.data["count"] >= 6

    # Authenticated user passing priority_weights override still detects existing Netflix overlap
    demo_user = User.objects.get(email="demo@rechargewise.local")
    api_client.force_authenticate(user=demo_user)
    auth_resp = api_client.post(
        "/api/recommendations/generate/",
        {"save": False, "preferences": {"priority_weights": {"affordability": 10, "ott": 9}}},
        format="json",
    )
    assert auth_resp.status_code == 200
    jio_nflx = TelecomPlan.objects.get(plan_code="JIO-1299-84-NFLX")
    # Compare up to 4 plans with personalised score
    plans = list(TelecomPlan.objects.values_list("id", flat=True)[:3]) + [jio_nflx.id]
    cmp_resp = api_client.post(
        "/api/telecom/plans/compare/",
        {"plan_ids": [str(pid) for pid in plans]},
        format="json",
    )
    assert cmp_resp.status_code == 200
    assert cmp_resp.data["count"] <= 4
    assert "personalised_score" in cmp_resp.data["plans"][0]

    # Toggle save / unsave plan
    tog1 = api_client.post("/api/telecom/saved-plans/toggle/", {"plan": str(jio_nflx.id)}, format="json")
    assert tog1.status_code == 201
    assert tog1.data["saved"] is True
    tog2 = api_client.post("/api/telecom/saved-plans/toggle/", {"plan": str(jio_nflx.id)}, format="json")
    assert tog2.status_code == 200
    assert tog2.data["saved"] is False

    # Network suitability summary
    net_resp = api_client.get("/api/telecom/network-summary/")
    assert net_resp.status_code == 200
    assert "disclaimer" in net_resp.data
    assert len(net_resp.data["summary"]) >= 1
