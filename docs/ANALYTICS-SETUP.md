# Resort measurement activation
No paid service has been enabled. In Vercel production environment variables:
- GA_MEASUREMENT_ID: create a GA4 web stream for https://resrtx.vercel.app, then enter its G- ID. Disable automatic enhanced measurement if you want only the explicit, minimized events; disable Google signals and ad personalization. GA4 uses opt-in analytics.
- ENABLE_VERCEL_ANALYTICS: set to 1 only after enabling Web Analytics and checking your plan and charges.
- VERCEL_SPEED_SCRIPT: optional, use the exact relative script path displayed in your project's Speed Insights setup. Check pricing before enabling.
Redeploy. Open a private browser, allow analytics, check GA4 Realtime and the browser network tab. Decline in a separate private session and confirm scripts are not requested. CEO route is excluded from analytics.
Events: page_view, add_to_cart, begin_checkout (review intent), order_copy_intent, discord_click, gta6_details_click, social_share_click. No purchase event because payment is outside the store; do not report clicks as sales or joins.
Use CEO campaign links with distinct utm_source for TikTok, X, Discord and other platforms. No ad tags or pixels added. Connect Search Console to GA4 from Admin after verification. Review retention and privacy settings.
