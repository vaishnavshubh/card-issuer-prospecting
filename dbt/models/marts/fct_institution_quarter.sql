-- Quarterly history, Dec 2019 to Jun 2026, for trend charts.
select q.*, d.size_tier, d.durbin_status, d.state
from {{ ref('int_institution_quarter') }} q
left join {{ ref('dim_institution') }} d using (institution_id)
