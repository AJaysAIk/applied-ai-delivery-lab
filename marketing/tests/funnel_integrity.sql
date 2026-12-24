select * from {{ ref('campaign_daily') }}
where orders > clicks or clicks > impressions or spend_pence < 0
