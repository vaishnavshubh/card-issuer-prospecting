select total
from (select sum(weight) as total from {{ ref('score_weights') }}) t
where abs(total - 1) > 0.0001
