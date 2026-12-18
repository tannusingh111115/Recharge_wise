from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from django.db.models import Avg, Q

from subscriptions.models import DigitalSubscription, SubscriptionTier, UserSubscription
from telecom.models import NetworkExperienceReport, TelecomPlan


DEFAULT_WEIGHTS = {
    "affordability": 8.0,
    "data": 7.0,
    "calling": 7.0,
    "validity": 6.0,
    "ott": 5.0,
    "ai": 4.0,
    "productivity": 4.0,
    "design": 2.0,
    "cloud": 3.0,
    "music": 4.0,
    "network": 5.0,
}


def _get_user_desired_slugs(prefs) -> set:
    desired = set()
    for field in (
        "preferred_ott_services",
        "preferred_music_services",
        "preferred_ai_services",
        "preferred_design_services",
        "preferred_productivity_services",
        "preferred_cloud_services",
    ):
        vals = getattr(prefs, field, None) or []
        for v in vals:
            if isinstance(v, str) and v.strip():
                desired.add(v.strip().lower())
    return desired


def _check_eligibility(plan: TelecomPlan, prefs, profile) -> Tuple[bool, List[str], List[str]]:
    met: List[str] = []
    unmet: List[str] = []
    flexible = prefs.flexible_constraints or {}

    # Connection type
    if plan.connection_type != prefs.connection_type:
        unmet.append(f"Connection type is {plan.connection_type} (preferred {prefs.connection_type})")
        return False, met, unmet
    met.append(f"Matches {plan.connection_type} connection")

    # Telecom circle
    user_circle = getattr(profile, "telecom_circle", None)
    if user_circle and not plan.is_pan_india:
        if not plan.circles.filter(id=user_circle.id).exists():
            unmet.append(f"Not available in {user_circle.name} circle")
            return False, met, unmet
        met.append(f"Available in {user_circle.name} circle")
    else:
        met.append("Pan-India / Circle compatible")

    # Operator preference
    if (
        not prefs.allow_operator_switch
        and prefs.current_operator_id
        and plan.operator_id != prefs.current_operator_id
    ):
        unmet.append(f"Operator is {plan.operator.short_name} (locked to {prefs.current_operator.short_name})")
        return False, met, unmet

    # Budget
    max_recharge = float(prefs.max_recharge_amount or 1000)
    if float(plan.price) > max_recharge:
        if not flexible.get("budget", False):
            unmet.append(f"Price ₹{plan.price} exceeds max recharge ₹{max_recharge:.0f}")
            return False, met, unmet
        unmet.append(f"Price ₹{plan.price} slightly above ₹{max_recharge:.0f} (flexible)")
    else:
        met.append(f"Within max recharge budget (₹{plan.price} ≤ ₹{max_recharge:.0f})")

    # Validity
    pref_val = int(prefs.preferred_validity_days or 28)
    if plan.validity_days < pref_val:
        if not flexible.get("validity", True):
            unmet.append(f"Validity {plan.validity_days}d is below {pref_val}d")
            return False, met, unmet
        unmet.append(f"Validity {plan.validity_days}d shorter than {pref_val}d (flexible)")
    else:
        met.append(f"Meets validity ({plan.validity_days} days)")

    # Data adequacy
    req_monthly_gb = float(prefs.monthly_data_gb or 0)
    plan_monthly_gb = plan.effective_total_data_gb * (30.0 / max(plan.validity_days, 1))
    if req_monthly_gb > 0 and plan_monthly_gb < req_monthly_gb * 0.75:
        if not flexible.get("data", True):
            unmet.append(f"~{plan_monthly_gb:.1f} GB/mo is below {req_monthly_gb:.0f} GB/mo requirement")
            return False, met, unmet
        unmet.append(f"Data (~{plan_monthly_gb:.1f} GB/mo) is below {req_monthly_gb:.0f} GB/mo target")
    else:
        met.append(f"Meets data need (~{plan_monthly_gb:.1f} GB/mo)")

    # 5G requirement
    if prefs.requires_5g and not plan.supports_5g:
        if not flexible.get("5g", False):
            unmet.append("Does not include 5G access")
            return False, met, unmet
        unmet.append("4G only (5G preferred)")
    elif plan.supports_5g:
        met.append("Supports 5G")

    return True, met, unmet


def _evaluate_subscriptions(
    plan: TelecomPlan,
    desired_slugs: set,
    owned_map: Dict[str, UserSubscription],
) -> Tuple[float, float, List[dict], List[dict]]:
    advertised_monthly = 0.0
    usable_monthly = 0.0
    relevant_list: List[dict] = []
    unused_or_overlapping: List[dict] = []

    for ps in plan.bundled_subscriptions.all():
        tier = ps.subscription_tier
        sub = tier.subscription
        # Monthly value scaled by how long the bundle lasts relative to plan validity
        tier_monthly = tier.monthly_equivalent_price
        coverage_ratio = min(1.0, ps.duration_days / max(plan.validity_days, 1))
        effective_monthly_val = round(tier_monthly * coverage_ratio, 2)
        advertised_monthly += effective_monthly_val

        slug_match = sub.slug.lower() in desired_slugs or sub.category.lower() in desired_slugs
        owned = owned_map.get(sub.slug.lower())

        if not ps.is_usable_certain:
            unused_or_overlapping.append(
                {
                    "service": sub.name,
                    "tier": tier.tier_name,
                    "reason": "Uncertain usability / strict redemption conditions",
                    "monthly_value": effective_monthly_val,
                    "status": "uncertain",
                }
            )
            continue

        if owned:
            owned_tier = owned.subscription_tier
            if owned.intent == UserSubscription.Intent.CONTINUE and not ps.extends_existing:
                unused_or_overlapping.append(
                    {
                        "service": sub.name,
                        "tier": tier.tier_name,
                        "reason": f"Overlaps with your existing {owned_tier.tier_name if owned_tier else 'subscription'} (set to continue)",
                        "monthly_value": effective_monthly_val,
                        "status": "overlapping",
                    }
                )
                continue
            if owned_tier and tier.tier_rank < owned_tier.tier_rank:
                unused_or_overlapping.append(
                    {
                        "service": sub.name,
                        "tier": tier.tier_name,
                        "reason": f"Bundle tier ({tier.tier_name}) is lower than your current {owned_tier.tier_name}",
                        "monthly_value": effective_monthly_val,
                        "status": "lower_tier",
                    }
                )
                continue

        if not slug_match:
            unused_or_overlapping.append(
                {
                    "service": sub.name,
                    "tier": tier.tier_name,
                    "reason": "Not in your preferred digital subscriptions",
                    "monthly_value": effective_monthly_val,
                    "status": "irrelevant",
                }
            )
            continue

        usable_monthly += effective_monthly_val
        relevant_list.append(
            {
                "service": sub.name,
                "category": sub.category,
                "tier": tier.tier_name,
                "duration_days": ps.duration_days,
                "monthly_value": effective_monthly_val,
                "redemption_required": ps.redemption_required,
                "replaces_or_extends": (
                    "Extends existing"
                    if owned and ps.extends_existing
                    else ("Replaces existing" if owned else "New benefit")
                ),
            }
        )

    return (
        round(advertised_monthly, 2),
        round(usable_monthly, 2),
        relevant_list,
        unused_or_overlapping,
    )


def score_single_plan(
    plan: TelecomPlan,
    user=None,
    prefs_override: Optional[dict] = None,
    cheapest_monthly_cost: Optional[float] = None,
) -> Dict[str, Any]:
    """Score a single TelecomPlan for a user or guest preferences dict.
    When both `user` (authenticated) and `prefs_override` are provided,
    the user's subscription inventory and circle are preserved while
    `prefs_override` fields (e.g. live priority sliders) override stored preferences.
    """
    class _MergedObj:
        pass

    if user and user.is_authenticated:
        base_prefs = user.preferences
        profile = user.profile
        owned_subs = UserSubscription.objects.select_related(
            "subscription_tier", "subscription_tier__subscription"
        ).filter(user=user)
        owned_map = {
            us.subscription_tier.subscription.slug.lower(): us
            for us in owned_subs
            if us.subscription_tier
        }
        if prefs_override:
            prefs = _MergedObj()
            for field in (
                "connection_type",
                "current_operator_id",
                "allow_operator_switch",
                "max_recharge_amount",
                "monthly_telecom_budget",
                "monthly_subscription_budget",
                "combined_monthly_budget",
                "preferred_validity_days",
                "monthly_data_gb",
                "daily_data_gb",
                "calling_requirement",
                "requires_5g",
                "preferred_ott_services",
                "preferred_music_services",
                "preferred_ai_services",
                "preferred_design_services",
                "preferred_productivity_services",
                "preferred_cloud_services",
                "priority_weights",
                "flexible_constraints",
            ):
                setattr(
                    prefs,
                    field,
                    prefs_override[field]
                    if field in prefs_override
                    else getattr(base_prefs, field),
                )
        else:
            prefs = base_prefs
    else:
        # Guest mode lightweight object
        prefs = _MergedObj()
        p = prefs_override or {}
        prefs.connection_type = p.get("connection_type", "prepaid")
        prefs.current_operator_id = p.get("current_operator_id")
        prefs.allow_operator_switch = p.get("allow_operator_switch", True)
        prefs.max_recharge_amount = p.get("max_recharge_amount", 1000)
        prefs.monthly_telecom_budget = p.get("monthly_telecom_budget", 350)
        prefs.monthly_subscription_budget = p.get("monthly_subscription_budget", 300)
        prefs.combined_monthly_budget = p.get("combined_monthly_budget", 650)
        prefs.preferred_validity_days = p.get("preferred_validity_days", 28)
        prefs.monthly_data_gb = p.get("monthly_data_gb", 30)
        prefs.daily_data_gb = p.get("daily_data_gb", 1.5)
        prefs.calling_requirement = p.get("calling_requirement", "unlimited")
        prefs.requires_5g = p.get("requires_5g", False)
        prefs.preferred_ott_services = p.get("preferred_ott_services", [])
        prefs.preferred_music_services = p.get("preferred_music_services", [])
        prefs.preferred_ai_services = p.get("preferred_ai_services", [])
        prefs.preferred_design_services = p.get("preferred_design_services", [])
        prefs.preferred_productivity_services = p.get("preferred_productivity_services", [])
        prefs.preferred_cloud_services = p.get("preferred_cloud_services", [])
        prefs.priority_weights = p.get("priority_weights", DEFAULT_WEIGHTS)
        prefs.flexible_constraints = p.get(
            "flexible_constraints", {"budget": True, "validity": True, "data": True}
        )
        profile = _MergedObj()
        profile.telecom_circle = None
        owned_map = {}

    eligible, met, unmet = _check_eligibility(plan, prefs, profile)
    desired_slugs = _get_user_desired_slugs(prefs)
    adv_val, usable_val, relevant_benefits, unused_benefits = _evaluate_subscriptions(
        plan, desired_slugs, owned_map
    )

    weights = {**DEFAULT_WEIGHTS, **(prefs.priority_weights or {})}
    monthly_cost = plan.monthly_equivalent_price
    budget = float(prefs.combined_monthly_budget or prefs.monthly_telecom_budget or 400)

    # 1. Affordability (0-100)
    net_effective_cost = max(0.0, monthly_cost - usable_val)
    if net_effective_cost <= budget * 0.6:
        afford_score = 100.0
    elif net_effective_cost <= budget:
        afford_score = 70.0 + 30.0 * (1 - (net_effective_cost / max(budget, 1)))
    else:
        over_ratio = (net_effective_cost - budget) / max(budget, 1)
        afford_score = max(10.0, 65.0 - over_ratio * 60.0)

    # 2. Data adequacy (0-100)
    req_data = max(float(prefs.monthly_data_gb or 15), 1.0)
    plan_monthly_data = plan.effective_total_data_gb * (30.0 / max(plan.validity_days, 1))
    data_ratio = plan_monthly_data / req_data
    if plan.is_unlimited_data or data_ratio >= 1.2:
        data_score = 100.0
    elif data_ratio >= 0.9:
        data_score = 85.0
    else:
        data_score = max(15.0, min(85.0, data_ratio * 85.0))

    # 3. Calling adequacy (0-100)
    if prefs.calling_requirement == "unlimited":
        calling_score = 100.0 if plan.calling_type == "unlimited" else (50.0 if plan.calling_type == "limited" else 0.0)
    elif prefs.calling_requirement == "moderate":
        calling_score = 100.0 if plan.calling_type in ("unlimited", "limited") else 20.0
    else:
        calling_score = 100.0

    # 4. Validity match (0-100)
    pref_val = max(int(prefs.preferred_validity_days or 28), 1)
    val_ratio = plan.validity_days / pref_val
    if val_ratio >= 1.0:
        validity_score = min(100.0, 85.0 + min(15.0, (val_ratio - 1.0) * 15.0))
    else:
        validity_score = max(20.0, val_ratio * 80.0)

    # 5. Relevant subscriptions (0-100) — only counts if user wants subscriptions!
    sub_weight = (
        float(weights.get("ott", 5))
        + float(weights.get("ai", 4))
        + float(weights.get("productivity", 4))
        + float(weights.get("music", 4))
        + float(weights.get("design", 2))
        + float(weights.get("cloud", 3))
    ) / 6.0
    if not desired_slugs:
        sub_score = 50.0
        sub_weight = 0.5  # Neutral when user doesn't care about subscriptions
    else:
        sub_budget = max(float(prefs.monthly_subscription_budget or 200), 100.0)
        sub_score = min(100.0, (usable_val / sub_budget) * 100.0)

    # 6. Network suitability (0-100)
    network_score = 75.0
    user_circle = getattr(profile, "telecom_circle", None)
    if user_circle:
        avg_rating = NetworkExperienceReport.objects.filter(
            operator=plan.operator, telecom_circle=user_circle
        ).aggregate(avg=Avg("rating_overall"))["avg"]
        if avg_rating:
            network_score = float(avg_rating) * 20.0
    if prefs.requires_5g and not plan.supports_5g:
        network_score = max(20.0, network_score - 35.0)

    criteria = [
        ("Affordability", float(weights.get("affordability", 8)), afford_score, f"Monthly equiv ₹{monthly_cost:.0f}, net after usable benefits ₹{net_effective_cost:.0f}"),
        ("Data Adequacy", float(weights.get("data", 7)), data_score, f"~{plan_monthly_data:.1f} GB/mo vs {req_data:.0f} GB/mo target"),
        ("Calling", float(weights.get("calling", 7)), calling_score, plan.calling_details),
        ("Validity", float(weights.get("validity", 6)), validity_score, f"{plan.validity_days} days vs {pref_val}d preferred"),
        ("Relevant Subscriptions", sub_weight, sub_score, f"₹{usable_val:.0f}/mo usable value ({len(relevant_benefits)} relevant)"),
        ("Network & 5G", float(weights.get("network", 5)), network_score, "5G ready" if plan.supports_5g else "4G"),
    ]

    total_weight = sum(w for _, w, _, _ in criteria) or 1.0
    score_total = round(sum(w * s for _, w, s, _ in criteria) / total_weight, 2)

    if cheapest_monthly_cost is None:
        cheapest_monthly_cost = monthly_cost
    incremental_value = round(usable_val - (monthly_cost - cheapest_monthly_cost), 2)

    disadvantages = []
    if unused_benefits:
        disadvantages.append(
            f"{len(unused_benefits)} bundled benefit(s) are unused or overlap with your existing subscriptions."
        )
    if float(plan.price) > float(prefs.max_recharge_amount or 1000):
        disadvantages.append(f"Upfront recharge of ₹{plan.price} exceeds your preferred cap.")
    if prefs.requires_5g and not plan.supports_5g:
        disadvantages.append("Does not include 5G network access.")
    if plan.availability_status == TelecomPlan.AvailabilityStatus.STALE:
        disadvantages.append("Plan data is marked stale and awaiting re-verification.")

    return {
        "eligible": eligible,
        "plan": plan,
        "score_total": score_total,
        "monthly_equivalent_cost": monthly_cost,
        "advertised_bundle_value": adv_val,
        "usable_benefit_value": usable_val,
        "incremental_value": incremental_value,
        "met_requirements": met,
        "unmet_requirements": unmet,
        "relevant_benefits": relevant_benefits,
        "unused_or_overlapping_benefits": unused_benefits,
        "disadvantages": disadvantages,
        "breakdowns": [
            {
                "criterion": c,
                "weight": round(w, 2),
                "raw_score": round(s, 2),
                "weighted_score": round((w * s) / total_weight, 2),
                "notes": n,
            }
            for c, w, s, n in criteria
        ],
    }


def generate_recommendations_for_user(
    user=None, prefs_override: Optional[dict] = None
) -> List[Dict[str, Any]]:
    plans = list(
        TelecomPlan.objects.filter(availability_status=TelecomPlan.AvailabilityStatus.ACTIVE)
        .select_related("operator", "eligibility")
        .prefetch_related(
            "circles",
            "benefits",
            "bundled_subscriptions__subscription_tier__subscription",
        )
    )
    if not plans:
        return []

    scored_all = [score_single_plan(p, user=user, prefs_override=prefs_override) for p in plans]
    eligible_pool = [s for s in scored_all if s["eligible"]]
    if not eligible_pool:
        eligible_pool = scored_all  # Fallback with clear unmet_requirements if strict filter leaves 0

    cheapest_cost = min(s["monthly_equivalent_cost"] for s in eligible_pool)
    # Recompute incremental_value relative to cheapest suitable plan
    for s in eligible_pool:
        s["incremental_value"] = round(
            s["usable_benefit_value"] - (s["monthly_equivalent_cost"] - cheapest_cost),
            2,
        )

    eligible_pool.sort(key=lambda x: x["score_total"], reverse=True)

    def _pick(category: str, key_fn, explanation_prefix: str) -> Optional[Dict[str, Any]]:
        ranked = sorted(eligible_pool, key=key_fn, reverse=True)
        if not ranked:
            return None
        winner = dict(ranked[0])
        runner_up = ranked[1] if len(ranked) > 1 else None
        winner["category"] = category
        winner["explanation_summary"] = (
            f"{explanation_prefix} Score: {winner['score_total']}/100. "
            f"Monthly cost: ₹{winner['monthly_equivalent_cost']:.0f}/mo, "
            f"Usable subscription value: ₹{winner['usable_benefit_value']:.0f}/mo."
        )
        winner["runner_up_comparison"] = (
            {
                "plan_name": runner_up["plan"].name,
                "operator": runner_up["plan"].operator.short_name,
                "price": float(runner_up["plan"].price),
                "score_total": runner_up["score_total"],
                "score_diff": round(winner["score_total"] - runner_up["score_total"], 2),
            }
            if runner_up
            else {}
        )
        winner["assumptions"] = [
            "Values normalised to a 30-day monthly equivalent.",
            "Only subscriptions matching your preferences and not overlapping with your kept inventory count toward usable value.",
        ]
        return winner

    results = []
    picks = [
        ("best_overall", lambda s: s["score_total"], "Highest personalised overall match across all your priorities."),
        ("cheapest_suitable", lambda s: -s["monthly_equivalent_cost"], "Lowest monthly equivalent cost among plans meeting your core needs."),
        ("best_bundle", lambda s: (s["usable_benefit_value"], s["score_total"]), "Delivers the highest usable bundled subscription value for your preferences."),
        ("long_validity", lambda s: (s["plan"].validity_days, s["score_total"]), "Maximises recharge validity to reduce frequent top-ups."),
        ("data_focused", lambda s: (s["plan"].effective_total_data_gb / max(float(s["plan"].price), 1), s["score_total"]), "Best data-per-rupee efficiency for heavy connectivity."),
        ("entertainment", lambda s: (sum(b["monthly_value"] for b in s["relevant_benefits"] if b["category"] in ("entertainment", "music")), s["score_total"]), "Best match for OTT video and music streaming."),
        ("productivity_ai", lambda s: (sum(b["monthly_value"] for b in s["relevant_benefits"] if b["category"] in ("ai", "productivity", "design", "cloud")), s["score_total"]), "Best match for AI, productivity, design, and cloud tools."),
        ("best_value", lambda s: (s["incremental_value"], s["score_total"]), "Best net incremental value compared to the cheapest standalone recharge."),
    ]

    for cat, fn, prefix in picks:
        picked = _pick(cat, fn, prefix)
        if picked:
            results.append(picked)

    return results


def optimize_bundle_vs_separate(
    user=None, period_days: int = 30, prefs_override: Optional[dict] = None
) -> Dict[str, Any]:
    """Compare Option A (Telecom Bundle), Option B (Cheapest Plan + Separate Subs), Option C (Mid-tier Alternative)."""
    recs = generate_recommendations_for_user(user=user, prefs_override=prefs_override)
    if not recs:
        return {"error": "No active plans available for optimisation."}

    by_cat = {r["category"]: r for r in recs}
    bundle_rec = by_cat.get("best_bundle") or by_cat.get("best_overall")
    cheapest_rec = by_cat.get("cheapest_suitable") or by_cat.get("best_overall")

    # Determine desired subscriptions not already covered
    if user and user.is_authenticated:
        desired_slugs = _get_user_desired_slugs(user.preferences)
    else:
        p = prefs_override or {}
        desired_slugs = set(
            s.lower()
            for k in (
                "preferred_ott_services",
                "preferred_music_services",
                "preferred_ai_services",
                "preferred_design_services",
                "preferred_productivity_services",
                "preferred_cloud_services",
            )
            for s in (p.get(k) or [])
        )

    desired_tiers = list(
        SubscriptionTier.objects.select_related("subscription")
        .filter(
            Q(subscription__slug__in=desired_slugs)
            | Q(subscription__category__in=desired_slugs),
            is_active=True,
        )
        .order_by("subscription__name", "tier_rank")
    )
    # Pick entry/standard tier per desired subscription
    chosen_sep_tiers = {}
    for t in desired_tiers:
        if t.subscription.slug not in chosen_sep_tiers:
            chosen_sep_tiers[t.subscription.slug] = t

    separate_subs_monthly = sum(t.monthly_equivalent_price for t in chosen_sep_tiers.values())
    scale = period_days / 30.0

    # Option A: Telecom Bundle
    opt_a_telecom = round(bundle_rec["monthly_equivalent_cost"] * scale, 2)
    # Check which desired subs are NOT in the bundle and would still need to be bought separately
    bundled_slugs = {
        ps.subscription_tier.subscription.slug
        for ps in bundle_rec["plan"].bundled_subscriptions.all()
    }
    remaining_sep_monthly = sum(
        t.monthly_equivalent_price
        for slug, t in chosen_sep_tiers.items()
        if slug not in bundled_slugs
    )
    opt_a_extra_subs = round(remaining_sep_monthly * scale, 2)
    opt_a_total = round(opt_a_telecom + opt_a_extra_subs, 2)

    # Option B: Cheapest suitable telecom + separate subscriptions
    opt_b_telecom = round(cheapest_rec["monthly_equivalent_cost"] * scale, 2)
    opt_b_subs = round(separate_subs_monthly * scale, 2)
    opt_b_total = round(opt_b_telecom + opt_b_subs, 2)

    # Option C: Best overall match + remaining separate subscriptions
    overall_rec = by_cat.get("best_overall") or bundle_rec
    overall_bundled_slugs = {
        ps.subscription_tier.subscription.slug
        for ps in overall_rec["plan"].bundled_subscriptions.all()
    }
    opt_c_telecom = round(overall_rec["monthly_equivalent_cost"] * scale, 2)
    opt_c_subs = round(
        sum(
            t.monthly_equivalent_price
            for slug, t in chosen_sep_tiers.items()
            if slug not in overall_bundled_slugs
        )
        * scale,
        2,
    )
    opt_c_total = round(opt_c_telecom + opt_c_subs, 2)

    options = [
        {
            "id": "option_a",
            "label": "Option A: Telecom Bundle Plan",
            "plan_name": bundle_rec["plan"].name,
            "operator": bundle_rec["plan"].operator.short_name,
            "telecom_cost": opt_a_telecom,
            "separate_subscriptions_cost": opt_a_extra_subs,
            "total_cost": opt_a_total,
            "relevant_benefits_count": len(bundle_rec["relevant_benefits"]),
            "unused_benefits_count": len(bundle_rec["unused_or_overlapping_benefits"]),
        },
        {
            "id": "option_b",
            "label": "Option B: Cheapest Telecom + Separate Subscriptions",
            "plan_name": cheapest_rec["plan"].name,
            "operator": cheapest_rec["plan"].operator.short_name,
            "telecom_cost": opt_b_telecom,
            "separate_subscriptions_cost": opt_b_subs,
            "total_cost": opt_b_total,
            "relevant_benefits_count": len(chosen_sep_tiers),
            "unused_benefits_count": 0,
        },
        {
            "id": "option_c",
            "label": "Option C: Best Overall Match + Remaining Subscriptions",
            "plan_name": overall_rec["plan"].name,
            "operator": overall_rec["plan"].operator.short_name,
            "telecom_cost": opt_c_telecom,
            "separate_subscriptions_cost": opt_c_subs,
            "total_cost": opt_c_total,
            "relevant_benefits_count": len(overall_rec["relevant_benefits"]),
            "unused_benefits_count": len(overall_rec["unused_or_overlapping_benefits"]),
        },
    ]

    best_opt = min(options, key=lambda o: o["total_cost"])
    savings_vs_worst = round(max(o["total_cost"] for o in options) - best_opt["total_cost"], 2)

    return {
        "period_days": period_days,
        "desired_subscriptions": [
            {
                "name": t.subscription.name,
                "tier": t.tier_name,
                "monthly_cost": t.monthly_equivalent_price,
            }
            for t in chosen_sep_tiers.values()
        ],
        "options": options,
        "recommended_option_id": best_opt["id"],
        "savings_over_highest": savings_vs_worst,
        "explanation": (
            f"{best_opt['label']} is the most cost-effective over {period_days} days at "
            f"₹{best_opt['total_cost']:.0f} (saving ₹{savings_vs_worst:.0f} compared to the most expensive combination)."
        ),
    }
