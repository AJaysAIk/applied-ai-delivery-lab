select 'aggregate_mismatch' as failure
where (select sum(spend_pence) from {{ ref('campaign_daily') }})
   != (select sum(spend_pence) from {{ ref('stg_campaigns') }})
or (select sum(revenue_pence) from {{ ref('campaign_daily') }})
   != (select sum(revenue_pence) from {{ ref('stg_campaigns') }})
