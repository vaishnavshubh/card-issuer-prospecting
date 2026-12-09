select
    concat('C-', {{ txt('CU_NUMBER') }})  as institution_id,
    {{ txt('CU_NUMBER') }}                as ncua_charter,
    {{ txt('CU_NAME') }}                  as institution_name,
    {{ txt('CITY') }}                     as city,
    {{ txt('STATE') }}                    as state,
    {{ txt('RSSD') }}                     as rssd
from {{ source('raw', 'ncua_institutions') }}
