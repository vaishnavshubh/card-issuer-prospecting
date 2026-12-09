-- Scenario A uses the Fed's published 2024 averages (all networks). Fail if they drift.
select s.scenario_id
from {{ ref('pricing_scenarios') }} s
cross join (select * from {{ ref('stg_fed__interchange') }}
            where year = 2024 and network = 'All Networks') f
where s.scenario_id like 'A%'
  and (abs(s.covered_debit_fee_usd - f.covered_avg_fee_usd) > 0.005
       or abs(s.exempt_debit_fee_usd - f.exempt_avg_fee_usd) > 0.005)
