-- Reg II status per issuer. One FRB entity can map to an FDIC cert or an NCUA charter.
with src as (select * from {{ source('raw', 'regii_exemption_list') }}),
ids as (
    select
        case
            when {{ txt('fdic_id') }} is not null and {{ txt('fdic_id') }} <> '0' then concat('B-', {{ txt('fdic_id') }})
            when {{ txt('ncua_id') }} is not null and {{ txt('ncua_id') }} <> '0' then concat('C-', {{ txt('ncua_id') }})
        end                                           as institution_id,
        {{ txt('frb_id') }}                           as frb_id,
        {{ txt('legal_name') }}                       as legal_name,
        case when {{ txt('status') }} = 'Exempt' then 'exempt' else 'covered' end as durbin_status
    from src
)
select institution_id, min(frb_id) as frb_id, min(legal_name) as legal_name,
       -- if any record for the institution is covered, treat it as covered
       case when max(case when durbin_status = 'covered' then 1 else 0 end) = 1
            then 'covered' else 'exempt' end as durbin_status
from ids
where institution_id is not null
group by institution_id
