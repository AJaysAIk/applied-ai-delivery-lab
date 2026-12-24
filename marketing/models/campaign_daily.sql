select campaign_id, cast(day as date) as day, currency,
       sum(spend_pence) as spend_pence, sum(revenue_pence) as revenue_pence,
       sum(impressions) as impressions, sum(clicks) as clicks, sum(orders) as orders,
       sum(revenue_pence) * 1.0 / nullif(sum(spend_pence), 0) as observed_roas,
       sum(clicks) * 1.0 / nullif(sum(impressions), 0) as click_rate
from {{ ref('stg_campaigns') }}
group by campaign_id, cast(day as date), currency
