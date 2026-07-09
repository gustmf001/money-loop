#!/bin/bash
SINCE=$(date -v-30d +%Y-%m-%d 2>/dev/null || date -d "30 days ago" +%Y-%m-%d)
cd /tmp/money-loop/raw

QUERIES=(
  "I need a website built:web_need"
  "I wish there was an app for:app_wish"
  "is there a tool that:tool_need"
  "how do I automate:automate_need"
  "frustrated with:frustrated"
  "need help with marketing:mkt_help"
  "need more customers:customer_need"
  "need content for:content_need"
  "social media is exhausting:social_tired"
  "alternative to:alternative"
  "paying too much for:too_expensive"
  "looking for an AI tool:ai_need"
  "scraping data:scrape_need"
  "bug in my app:bug_need"
  "site is slow:slow_need"
  "lost my data:data_loss"
  "integration problem:integration_need"
  "need a landing page:landing"
  "I need a logo:logo_need"
  "small business website:small_biz"
  "shopify help:ecom_help"
  "no time to post content:content_time"
  "DM automation:dm_auto"
  "I need leads:leads_need"
  "looking for clients:client_need"
  "app is crashing:app_crash"
  "wordpress broken:wp_broken"
  "no conversions:conversions"
  "website not ranking:seo_need"
  "hire someone to build:hire_build"
  "recommend a tool:tool_rec"
  "workflow is manual:manual_workflow"
  "I need a CRM:crm_need"
  "data entry is killing me:data_entry"
  "find me a freelancer:freelance_need"
  "who can build this:build_help"
  "paying for consulting:consult_need"
)

for item in "${QUERIES[@]}"; do
  q="${item%%:*}"
  tag="${item##*:}"
  [ -f "${tag}.json" ] && [ -s "${tag}.json" ] && continue
  timeout 20 twitter search "$q" -n 20 --since "$SINCE" --json > "${tag}.json" 2>/dev/null
  echo "  [done] $tag"
done
echo "ALL DONE"
