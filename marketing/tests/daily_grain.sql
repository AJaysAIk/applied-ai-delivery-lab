select campaign_id, day from {{ ref('campaign_daily') }}
group by campaign_id, day having count(*) != 1
