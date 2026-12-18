import os
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import UserPreferences, UserProfile
from automation.models import DataSource
from notifications.models import Notification, NotificationPreference
from subscriptions.models import (
    DigitalSubscription,
    SubscriptionProvider,
    SubscriptionTier,
    UserSubscription,
)
from telecom.models import (
    NetworkExperienceReport,
    Operator,
    PlanBenefit,
    PlanEligibility,
    PlanSubscription,
    TelecomCircle,
    TelecomPlan,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed RechargeWise with clearly labelled demonstration telecom plans, subscriptions, circles, data sources, and demo accounts."

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate()

        # 1. Operators
        operators_data = [
            ("Reliance Jio", "jio", "Jio", "https://www.jio.com", "https://www.jio.com/selfcare/plans/mobility/prepaid-plans-list/", "#0A2885", True, True, True),
            ("Bharti Airtel", "airtel", "Airtel", "https://www.airtel.in", "https://www.airtel.in/recharge-online", "#E40000", True, True, True),
            ("Vodafone Idea", "vi", "Vi", "https://www.myvi.in", "https://www.myvi.in/prepaid/online-mobile-recharge", "#EE2737", True, True, True),
            ("BSNL", "bsnl", "BSNL", "https://www.bsnl.co.in", "https://portal.bsnl.in/myportal/quickrecharge.do", "#005BAC", True, True, False),
        ]
        op_map = {}
        for name, slug, short, web, rech, color, pre, post, g5 in operators_data:
            op, _ = Operator.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "short_name": short,
                    "website_url": web,
                    "recharge_url": rech,
                    "brand_color": color,
                    "supports_prepaid": pre,
                    "supports_postpaid": post,
                    "supports_5g": g5,
                },
            )
            op_map[slug] = op

        # 2. Telecom Circles
        circles_data = [
            ("Delhi NCR", "DL", "North", ["New Delhi", "Gurugram", "Noida"]),
            ("Mumbai", "MU", "West", ["Mumbai", "Thane", "Navi Mumbai"]),
            ("Maharashtra & Goa", "MH", "West", ["Pune", "Nagpur", "Nashik", "Panaji"]),
            ("Karnataka", "KA", "South", ["Bengaluru", "Mysuru", "Mangaluru"]),
            ("Tamil Nadu", "TN", "South", ["Chennai", "Coimbatore", "Madurai"]),
            ("Andhra Pradesh & Telangana", "AP", "South", ["Hyderabad", "Visakhapatnam", "Vijayawada"]),
            ("Gujarat", "GJ", "West", ["Ahmedabad", "Surat", "Vadodara"]),
            ("West Bengal & Kolkata", "WB", "East", ["Kolkata", "Siliguri", "Durgapur"]),
            ("Uttar Pradesh (East)", "UPE", "North", ["Lucknow", "Varanasi", "Kanpur"]),
            ("Rajasthan", "RJ", "North", ["Jaipur", "Udaipur", "Jodhpur"]),
            ("Kerala", "KL", "South", ["Kochi", "Thiruvananthapuram", "Kozhikode"]),
        ]
        circle_map = {}
        for name, code, region, cities in circles_data:
            c, _ = TelecomCircle.objects.update_or_create(
                code=code,
                defaults={"name": name, "region": region, "major_cities": cities},
            )
            circle_map[code] = c

        # 3. Digital Subscriptions & Tiers (Demonstration Data)
        subs_spec = [
            # Entertainment
            ("Netflix", "netflix", "Netflix Inc.", "entertainment", "https://www.netflix.com/in/", [
                ("Mobile", 1, 149, 30, "Monthly", ["480p SD", "1 mobile/tablet device"], "Mobile & tablet only; no TV"),
                ("Basic", 2, 199, 30, "Monthly", ["720p HD", "1 screen at a time", "TV + Laptop + Mobile"], "Single stream"),
                ("Standard", 3, 499, 30, "Monthly", ["1080p Full HD", "2 screens simultaneously"], "Max 2 devices"),
            ]),
            ("Amazon Prime Video", "prime-video", "Amazon", "entertainment", "https://www.primevideo.com/", [
                ("Prime Lite", 1, 799, 365, "Yearly", ["HD streaming", "1 device", "Ad-supported"], "Includes ads; 1 device"),
                ("Prime Full", 2, 1499, 365, "Yearly", ["4K UHD", "Prime Shopping", "Prime Music"], "Annual billing"),
            ]),
            ("JioHotstar", "jiohotstar", "JioStar", "entertainment", "https://www.hotstar.com/in", [
                ("Mobile", 1, 149, 90, "Quarterly", ["720p HD", "1 mobile device", "Live sports & shows"], "Ad-supported, mobile only"),
                ("Super", 2, 299, 90, "Quarterly", ["1080p Full HD", "2 devices (TV + Mobile)"], "Ad-supported on movies/shows"),
            ]),
            ("Sony LIV", "sonyliv", "Sony Pictures Networks", "entertainment", "https://www.sonyliv.com/", [
                ("LIV Premium Monthly", 1, 299, 30, "Monthly", ["1080p HD", "Sports & Originals", "1-2 devices"], "TV ads on live sports"),
            ]),
            ("ZEE5", "zee5", "ZEE Entertainment", "entertainment", "https://www.zee5.com/", [
                ("Premium HD", 1, 199, 30, "Monthly", ["1080p HD", "Regional & Hindi movies"], "2 screens"),
            ]),
            # Music
            ("Spotify", "spotify", "Spotify AB", "music", "https://www.spotify.com/in-en/premium/", [
                ("Individual", 1, 119, 30, "Monthly", ["Ad-free music", "Offline downloads", "320kbps audio"], "Single account"),
            ]),
            ("YouTube Music", "youtube-music", "Google", "music", "https://music.youtube.com/", [
                ("Individual", 1, 99, 30, "Monthly", ["Ad-free music", "Background play", "Downloads"], "Audio only (not full YT Premium)"),
            ]),
            ("Apple Music", "apple-music", "Apple", "music", "https://www.apple.com/in/apple-music/", [
                ("Individual", 1, 99, 30, "Monthly", ["Lossless & Spatial Audio", "Ad-free"], "Single user"),
            ]),
            # AI
            ("ChatGPT", "chatgpt", "OpenAI", "ai", "https://chatgpt.com/pricing", [
                ("Plus", 2, 1950, 30, "Monthly", ["Higher message limits", "Advanced models", "Voice & Image tools"], "Approx INR equivalent of $20/mo"),
            ]),
            ("Google Gemini", "google-gemini", "Google", "ai", "https://one.google.com/about/plans", [
                ("AI Premium (2TB)", 2, 1950, 30, "Monthly", ["Gemini Advanced", "2 TB Google One storage", "Workspace AI"], "Single user"),
            ]),
            # Design
            ("Canva", "canva", "Canva", "design", "https://www.canva.com/pricing/", [
                ("Pro", 2, 500, 30, "Monthly", ["Brand kits", "Background remover", "Premium templates"], "1 user"),
            ]),
            ("Adobe Creative Cloud", "adobe-cc", "Adobe", "design", "https://www.adobe.com/in/creativecloud/plans.html", [
                ("Photography Plan (20GB)", 1, 798, 30, "Monthly", ["Photoshop", "Lightroom", "20GB Cloud"], "Annual commitment"),
            ]),
            # Productivity
            ("Microsoft 365", "microsoft-365", "Microsoft", "productivity", "https://www.microsoft.com/en-in/microsoft-365", [
                ("Personal", 1, 489, 30, "Monthly", ["Word, Excel, PowerPoint", "1 TB OneDrive", "Copilot features"], "1 user"),
            ]),
            # Cloud
            ("Google One", "google-one", "Google", "cloud", "https://one.google.com/", [
                ("Basic 100GB", 1, 130, 30, "Monthly", ["100 GB Cloud Storage", "Share with 5 family members"], "Storage only"),
                ("Standard 200GB", 2, 210, 30, "Monthly", ["200 GB Cloud Storage", "Family sharing"], "Storage only"),
            ]),
            ("iCloud+", "icloud-plus", "Apple", "cloud", "https://www.apple.com/in/icloud/", [
                ("50GB", 1, 75, 30, "Monthly", ["50 GB iCloud Storage", "Private Relay", "Hide My Email"], "Apple ecosystem"),
            ]),
        ]

        tier_lookup = {}
        for sub_name, slug, prov_name, cat, url, tiers in subs_spec:
            prov, _ = SubscriptionProvider.objects.get_or_create(
                slug=prov_name.lower().replace(" ", "-").replace(".", ""),
                defaults={"name": prov_name, "website_url": url},
            )
            sub, _ = DigitalSubscription.objects.update_or_create(
                slug=slug,
                defaults={
                    "provider": prov,
                    "name": sub_name,
                    "category": cat,
                    "official_purchase_url": url,
                    "last_verified_at": now,
                    "data_source": "Clearly Labelled Demonstration Data",
                    "is_demonstration_data": True,
                },
            )
            for t_name, rank, price, days, cycle, feats, lim in tiers:
                tier, _ = SubscriptionTier.objects.update_or_create(
                    subscription=sub,
                    tier_name=t_name,
                    defaults={
                        "tier_rank": rank,
                        "price": price,
                        "billing_duration_days": days,
                        "billing_cycle_label": cycle,
                        "features": feats,
                        "limitations": lim,
                        "last_verified_at": now,
                    },
                )
                tier_lookup[f"{slug}:{t_name.lower()}"] = tier

        # 4. Telecom Plans (Demonstration Data across Jio, Airtel, Vi, BSNL)
        plans_spec = [
            # Jio
            ("jio", "JIO-299-28", "Jio Value 1.5GB/day", "prepaid", 299, 28, 1.5, None, True, "unlimited", "Unlimited Local, STD & Roaming", "100 SMS/day", "", "", True, []),
            ("jio", "JIO-349-28-5G", "Jio True 5G 2GB/day", "prepaid", 349, 28, 2.0, None, True, "unlimited", "Unlimited Local, STD & Roaming", "100 SMS/day", "JioHotstar Mobile (demo)", "JioCloud 50GB", True, [
                ("jiohotstar:mobile", 90, True, "Redeem via MyJio app"),
            ]),
            ("jio", "JIO-859-84-5G", "Jio 84-Day Popular 5G", "prepaid", 859, 84, 2.0, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "JioHotstar Mobile", "True 5G Unlimited", True, [
                ("jiohotstar:mobile", 90, True, "Activate via MyJio"),
            ]),
            ("jio", "JIO-1049-84-OTT", "Jio Entertainment Bundle 84D", "prepaid", 1049, 84, 2.0, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Sony LIV + ZEE5", "True 5G Unlimited", True, [
                ("sonyliv:liv premium monthly", 84, True, "Via JioTV Mobile App"),
                ("zee5:premium hd", 84, True, "Via JioTV Mobile App"),
            ]),
            ("jio", "JIO-1299-84-NFLX", "Jio Netflix Mobile 84D", "prepaid", 1299, 84, 2.0, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Netflix Mobile", "True 5G Unlimited", True, [
                ("netflix:mobile", 84, True, "Link Netflix account in MyJio"),
            ]),
            ("jio", "JIO-3599-365-5G", "Jio Annual 2.5GB/day 5G", "prepaid", 3599, 365, 2.5, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "JioHotstar Mobile", "Annual convenience", True, [
                ("jiohotstar:mobile", 90, True, "MyJio activation"),
            ]),
            # Airtel
            ("airtel", "AIR-199-28", "Airtel Basic 2GB Total", "prepaid", 199, 28, None, 2.0, False, "unlimited", "Unlimited Calls", "100 SMS/day", "", "Apollo 24|7 Circle", True, []),
            ("airtel", "AIR-379-30-5G", "Airtel 1-Month 2GB/day 5G", "prepaid", 379, 30, 2.0, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Xstream Play", "Unlimited 5G + Spam Alert", True, []),
            ("airtel", "AIR-979-84-OTT", "Airtel 84D Entertainment 5G", "prepaid", 979, 84, 2.0, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Prime Video + Xstream", "Unlimited 5G", True, [
                ("prime-video:prime lite", 84, True, "Claim in Airtel Thanks App"),
            ]),
            ("airtel", "AIR-1199-84-AI", "Airtel Creator & Cloud 84D (Demo)", "prepaid", 1199, 84, 2.5, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Prime Lite + Google One 100GB", "Perplexity / AI Partner Promo (Demo)", True, [
                ("prime-video:prime lite", 84, True, "Claim in Airtel Thanks App"),
                ("google-one:basic 100gb", 84, True, "Claim via Airtel Thanks"),
            ]),
            ("airtel", "AIR-549-POST", "Airtel Postpaid 549", "postpaid", 549, 30, None, 75.0, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Prime + JioHotstar", "Data rollover up to 200GB", True, [
                ("prime-video:prime lite", 180, True, "Claim in Airtel Thanks"),
                ("jiohotstar:mobile", 90, True, "Claim in Airtel Thanks"),
            ]),
            # Vi
            ("vi", "VI-299-28", "Vi Hero 1GB/day", "prepaid", 299, 28, 1.0, None, False, "unlimited", "Unlimited Calls", "100 SMS/day", "", "Night Binge Data", True, []),
            ("vi", "VI-365-28-5G", "Vi SuperHero 2GB/day", "prepaid", 365, 28, 2.0, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Vi Movies & TV", "12AM-12PM Unlimited Data", True, []),
            ("vi", "VI-994-84-OTT", "Vi Netflix Basic 84D (Demo)", "prepaid", 994, 84, 2.0, None, True, "unlimited", "Unlimited Calls", "100 SMS/day", "Netflix Basic (TV+Mobile)", "Weekend Data Rollover", True, [
                ("netflix:basic", 84, True, "Activate via Vi App"),
            ]),
            ("vi", "VI-1199-84-MUSIC", "Vi Music & OTT 84D (Demo)", "prepaid", 1199, 84, 2.5, None, False, "unlimited", "Unlimited Calls", "100 SMS/day", "Sony LIV + Spotify", "Weekend Data Rollover", False, [
                ("sonyliv:liv premium monthly", 84, True, "Activate via Vi App"),
                ("spotify:individual", 84, True, "Redeem coupon in Vi App"),
            ]),
            # BSNL
            ("bsnl", "BSNL-107-35", "BSNL Budget Voice 35D", "prepaid", 107, 35, None, 3.0, False, "limited", "200 Mins Free", "Basic SMS", "", "Lowest entry validity", True, []),
            ("bsnl", "BSNL-229-30", "BSNL 2GB/day Monthly", "prepaid", 229, 30, 2.0, None, False, "unlimited", "Unlimited Calls", "100 SMS/day", "", "4G where available", True, []),
            ("bsnl", "BSNL-599-84", "BSNL 3GB/day 84D", "prepaid", 599, 84, 3.0, None, False, "unlimited", "Unlimited Calls", "100 SMS/day", "", "High data value", True, []),
            ("bsnl", "BSNL-1999-365", "BSNL Annual 600GB", "prepaid", 1999, 365, None, 600.0, False, "unlimited", "Unlimited Calls", "100 SMS/day", "", "Long-validity budget", True, []),
        ]

        for (
            op_slug, code, name, conn_type, price, val, d_data, t_data, is_5g,
            call_type, call_det, sms_det, ott_sum, other_sum, pan_india, bundled
        ) in plans_spec:
            op = op_map[op_slug]
            plan, _ = TelecomPlan.objects.update_or_create(
                operator=op,
                plan_code=code,
                defaults={
                    "name": name,
                    "connection_type": conn_type,
                    "price": price,
                    "validity_days": val,
                    "daily_data_gb": d_data,
                    "total_data_gb": t_data,
                    "supports_4g": True,
                    "supports_5g": is_5g,
                    "calling_type": call_type,
                    "calling_details": call_det,
                    "sms_details": sms_det,
                    "ott_summary": ott_sum,
                    "other_benefits_summary": other_sum,
                    "is_pan_india": pan_india,
                    "effective_date": today,
                    "last_checked_at": now,
                    "last_verified_at": now,
                    "source_url": op.recharge_url,
                    "source_type": TelecomPlan.SourceType.DEMONSTRATION,
                    "availability_status": TelecomPlan.AvailabilityStatus.ACTIVE,
                    "is_demonstration_data": True,
                    "purchase_url": op.recharge_url,
                },
            )
            if not pan_india:
                plan.circles.set([circle_map["DL"], circle_map["MU"], circle_map["KA"]])

            PlanEligibility.objects.get_or_create(
                plan=plan,
                defaults={"requires_5g_handset": is_5g, "notes": "Standard KYC & active SIM required."},
            )
            if other_sum:
                PlanBenefit.objects.get_or_create(
                    plan=plan,
                    title=other_sum,
                    defaults={"category": "telecom_perk", "description": other_sum},
                )
            for tier_key, dur_days, redemp, instr in bundled:
                tier = tier_lookup.get(tier_key)
                if tier:
                    PlanSubscription.objects.update_or_create(
                        plan=plan,
                        subscription_tier=tier,
                        defaults={
                            "duration_days": dur_days,
                            "redemption_required": redemp,
                            "redemption_instructions": instr,
                            "is_usable_certain": True,
                        },
                    )

        # 5. Data Sources
        sources_spec = [
            ("Reliance Jio Official Feed", "jio-official", "jio_official", "official_website", "https://www.jio.com"),
            ("Airtel Official Feed", "airtel-official", "airtel_official", "official_website", "https://www.airtel.in"),
            ("Vi Official Feed", "vi-official", "vi_official", "official_website", "https://www.myvi.in"),
            ("BSNL Official Feed", "bsnl-official", "bsnl_official", "official_website", "https://www.bsnl.co.in"),
            ("TRAI Tariff Portal", "trai-tariffs", "trai_tariffs", "trai", "https://www.trai.gov.in"),
            ("OTT Subscription Providers", "ott-providers", "ott_providers", "partner_api", ""),
            ("AI Service Providers", "ai-providers", "ai_providers", "partner_api", ""),
            ("Productivity & Cloud Providers", "productivity-providers", "productivity_providers", "partner_api", ""),
            ("Admin CSV / Structured Import", "admin-csv-import", "csv_import", "admin_manual", ""),
        ]
        for s_name, s_slug, a_key, s_type, b_url in sources_spec:
            DataSource.objects.get_or_create(
                slug=s_slug,
                defaults={
                    "name": s_name,
                    "adapter_key": a_key,
                    "source_type": s_type,
                    "base_url": b_url,
                    "status": (
                        DataSource.Status.HEALTHY
                        if a_key == "csv_import"
                        else DataSource.Status.REQUIRES_CONFIG
                    ),
                    "notes": (
                        "Ready for Admin CSV/JSON imports."
                        if a_key == "csv_import"
                        else "Awaiting authorised external feed URL/API key in .env."
                    ),
                },
            )

        # 6. Network Experience Reports
        for op_slug, c_code, ov, g5, ind, src, msg in [
            ("jio", "DL", 5, 5, 4, "third_party_measurement", "Strong 5G footprint across Delhi NCR"),
            ("airtel", "DL", 4, 4, 5, "third_party_measurement", "Consistent indoor voice and 4G/5G handoff"),
            ("vi", "MU", 4, 3, 4, "user_reported", "Good speeds in South & Central Mumbai"),
            ("bsnl", "KL", 4, None, 4, "user_reported", "Reliable rural and town coverage in Kerala"),
        ]:
            NetworkExperienceReport.objects.get_or_create(
                operator=op_map[op_slug],
                telecom_circle=circle_map[c_code],
                source_type=src,
                comment=msg,
                defaults={"rating_overall": ov, "rating_5g": g5, "rating_indoor": ind},
            )

        # 7. Demo User & Demo Admin
        demo_email = os.environ.get("DEMO_USER_EMAIL", "demo@rechargewise.local")
        demo_pass = os.environ.get("DEMO_USER_PASSWORD", "RechargeWise!Demo2026")
        demo_user, created = User.objects.get_or_create(
            email=demo_email,
            defaults={"role": User.Role.USER, "is_email_verified": True},
        )
        if created:
            demo_user.set_password(demo_pass)
            demo_user.save()
        UserProfile.objects.get_or_create(
            user=demo_user,
            defaults={
                "display_name": "Aarav (Demo)",
                "occupation": UserProfile.Occupation.PROFESSIONAL,
                "city": "Bengaluru",
                "telecom_circle": circle_map["KA"],
            },
        )
        UserPreferences.objects.get_or_create(
            user=demo_user,
            defaults={
                "current_operator": op_map["jio"],
                "monthly_data_gb": 50,
                "daily_data_gb": 2.0,
                "preferred_validity_days": 84,
                "requires_5g": True,
                "preferred_ott_services": ["netflix", "jiohotstar"],
                "preferred_ai_services": ["google-gemini"],
                "monthly_telecom_budget": 450,
                "monthly_subscription_budget": 350,
                "combined_monthly_budget": 800,
                "max_recharge_amount": 1400,
                "current_recharge_expiry_date": today + timedelta(days=4),
                "onboarding_completed": True,
                "priority_weights": {
                    "affordability": 8,
                    "data": 8,
                    "calling": 7,
                    "validity": 7,
                    "ott": 7,
                    "ai": 6,
                    "productivity": 4,
                    "design": 2,
                    "cloud": 5,
                    "music": 4,
                },
            },
        )
        NotificationPreference.objects.get_or_create(user=demo_user)
        if "netflix:basic" in tier_lookup:
            UserSubscription.objects.get_or_create(
                user=demo_user,
                subscription_tier=tier_lookup["netflix:basic"],
                defaults={
                    "intent": UserSubscription.Intent.CONTINUE,
                    "renewal_date": today + timedelta(days=3),
                    "notes": "Shared family TV plan — keep active",
                },
            )
        Notification.objects.get_or_create(
            user=demo_user,
            title="Welcome to RechargeWise (Demo)",
            defaults={
                "notification_type": Notification.Type.BETTER_PLAN,
                "message": "Your profile is ready! Explore personalised recommendations and test the Bundle Optimiser.",
            },
        )

        admin_email = os.environ.get("DEMO_ADMIN_EMAIL", "admin@rechargewise.local")
        admin_pass = os.environ.get("DEMO_ADMIN_PASSWORD", "RechargeWise!Admin2026")
        admin_user, a_created = User.objects.get_or_create(
            email=admin_email,
            defaults={
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "is_email_verified": True,
            },
        )
        if a_created:
            admin_user.set_password(admin_pass)
            admin_user.save()
        UserProfile.objects.get_or_create(user=admin_user, defaults={"display_name": "RechargeWise Admin"})
        UserPreferences.objects.get_or_create(user=admin_user)
        NotificationPreference.objects.get_or_create(user=admin_user)

        self.stdout.write(self.style.SUCCESS("RechargeWise demonstration database seeded successfully."))
