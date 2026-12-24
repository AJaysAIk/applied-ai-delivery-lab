with distinct_events as (
    select distinct event_id, campaign_id, day, version, currency, spend_pence,
           revenue_pence, impressions, clicks, orders
    from {{ ref('raw_campaigns') }}
    where valid = 1
), numbered as (
    select *, row_number() over (
        partition by campaign_id, day order by version desc, event_id desc
    ) as revision_rank
    from distinct_events
)
select * exclude (revision_rank) from numbered where revision_rank = 1
