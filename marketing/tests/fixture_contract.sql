select 'fixture_contract' as failure
where (select count(*) from {{ ref('stg_campaigns') }}) != 91
   or (select count(*) from {{ ref('quarantine') }}) != 3
   or (select spend_pence from {{ ref('stg_campaigns') }} where event_id='correction-0') != 1250
   or (select observed_roas is not null from {{ ref('campaign_daily') }} where campaign_id='organic')
