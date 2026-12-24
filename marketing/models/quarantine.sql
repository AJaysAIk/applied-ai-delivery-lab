select * from {{ ref('raw_campaigns') }} where valid = 0
