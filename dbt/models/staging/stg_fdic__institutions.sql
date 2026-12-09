select
    concat('B-', {{ txt('CERT') }})       as institution_id,
    {{ txt('CERT') }}                     as fdic_cert,
    {{ txt('NAME') }}                     as institution_name,
    {{ txt('CITY') }}                     as city,
    {{ txt('STALP') }}                    as state,
    {{ txt('BKCLASS') }}                  as charter_class,
    {{ txt('NAMEHCR') }}                  as holding_company,
    {{ txt('RSSDHCR') }}                  as holding_company_rssd,
    {{ num('LATITUDE') }}                 as latitude,
    {{ num('LONGITUDE') }}                as longitude,
    {{ txt('WEBADDR') }}                  as website,
    {{ txt('SPECGRPN') }}                 as fdic_specialty_group,
    {{ txt('INSTCRCD') }} = '1'           as is_credit_card_specialist
from {{ source('raw', 'fdic_institutions') }}
