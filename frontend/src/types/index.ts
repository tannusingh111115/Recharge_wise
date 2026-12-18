export type ThemeMode = "light" | "dark" | "system";

export interface Operator {
  id: number;
  name: string;
  slug: string;
  short_name: string;
  website_url: string;
  recharge_url: string;
  supports_prepaid: boolean;
  supports_postpaid: boolean;
  supports_5g: boolean;
  brand_color: string;
}

export interface TelecomCircle {
  id: number;
  name: string;
  code: string;
  region: string;
  major_cities: string[];
}

export interface SubscriptionTier {
  id: string;
  subscription: string;
  subscription_name: string;
  subscription_category: string;
  tier_name: string;
  tier_rank: number;
  price: string;
  billing_duration_days: number;
  billing_cycle_label: string;
  monthly_equivalent_price: number;
  features: string[];
  limitations: string;
  device_restrictions: string;
  user_restrictions: string;
  promotional_offer: string;
}

export interface DigitalSubscription {
  id: string;
  provider_name: string;
  name: string;
  slug: string;
  category: string;
  description: string;
  country_availability: string;
  official_purchase_url: string;
  last_verified_at: string | null;
  data_source: string;
  is_demonstration_data: boolean;
  tiers: SubscriptionTier[];
}

export interface UserSubscription {
  id: string;
  subscription_tier: string | null;
  tier_details?: SubscriptionTier;
  custom_service_name: string;
  monthly_cost_override: string | null;
  renewal_date: string | null;
  expiry_date: string | null;
  intent: "continue" | "replace" | "cancel";
  notes: string;
}

export interface PlanSubscription {
  id: number;
  subscription_tier: string;
  tier: SubscriptionTier;
  duration_days: number;
  redemption_required: boolean;
  redemption_instructions: string;
  replaces_existing: boolean;
  extends_existing: boolean;
  is_usable_certain: boolean;
}

export interface TelecomPlan {
  id: string;
  operator: number;
  operator_detail: Operator;
  plan_code: string;
  name: string;
  connection_type: "prepaid" | "postpaid";
  price: string;
  validity_days: number;
  daily_data_gb: string | null;
  total_data_gb: string | null;
  effective_total_data_gb: number;
  monthly_equivalent_price: number;
  is_unlimited_data: boolean;
  post_quota_speed: string;
  calling_type: string;
  calling_details: string;
  sms_details: string;
  supports_4g: boolean;
  supports_5g: boolean;
  is_pan_india: boolean;
  circles_detail: TelecomCircle[];
  eligibility_conditions: string;
  ott_summary: string;
  other_benefits_summary: string;
  last_verified_at: string | null;
  source_url: string;
  source_type: string;
  availability_status: string;
  is_demonstration_data: boolean;
  purchase_url: string;
  bundled_subscriptions: PlanSubscription[];
  personalised_score?: number;
  usable_benefit_value?: number;
}

export interface RecommendationItem {
  category: string;
  plan: string;
  plan_detail: TelecomPlan;
  score_total: number;
  monthly_equivalent_cost: number;
  advertised_bundle_value: number;
  usable_benefit_value: number;
  incremental_value: number;
  explanation_summary: string;
  met_requirements: string[];
  unmet_requirements: string[];
  relevant_benefits: Array<{
    service: string;
    category: string;
    tier: string;
    duration_days: number;
    monthly_value: number;
    redemption_required: boolean;
    replaces_or_extends: string;
  }>;
  unused_or_overlapping_benefits: Array<{
    service: string;
    tier: string;
    reason: string;
    monthly_value: number;
    status: string;
  }>;
  disadvantages: string[];
  runner_up_comparison: {
    plan_name?: string;
    operator?: string;
    price?: number;
    score_total?: number;
    score_diff?: number;
  };
  assumptions: string[];
  breakdowns: Array<{
    criterion: string;
    weight: number;
    raw_score: number;
    weighted_score: number;
    notes: string;
  }>;
}

export interface UserPreferences {
  current_operator: number | null;
  current_operator_name?: string;
  allow_operator_switch: boolean;
  connection_type: "prepaid" | "postpaid";
  current_recharge_amount: string | null;
  monthly_data_gb: string;
  daily_data_gb: string;
  data_preference: "daily" | "monthly" | "any";
  calling_requirement: "unlimited" | "moderate" | "minimal";
  sms_requirement: string;
  preferred_validity_days: number;
  requires_5g: boolean;
  preferred_ott_services: string[];
  preferred_music_services: string[];
  preferred_ai_services: string[];
  preferred_design_services: string[];
  preferred_productivity_services: string[];
  preferred_cloud_services: string[];
  monthly_telecom_budget: string;
  monthly_subscription_budget: string;
  combined_monthly_budget: string;
  max_recharge_amount: string;
  priority_weights: Record<string, number>;
  flexible_constraints: Record<string, boolean>;
  current_recharge_expiry_date: string | null;
  onboarding_completed: boolean;
}

export interface User {
  id: string;
  email: string;
  role: "user" | "moderator" | "admin";
  is_email_verified: boolean;
  profile: {
    display_name: string;
    age_group: string;
    occupation: string;
    city: string;
    telecom_circle: number | null;
    telecom_circle_name?: string;
    theme_preference: ThemeMode;
    consent_location: boolean;
    consent_analytics: boolean;
    consent_notifications: boolean;
  };
  preferences: UserPreferences;
}
