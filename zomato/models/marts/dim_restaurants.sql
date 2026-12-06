-- select
-- restaurant_id,
-- restaurant_name,
-- city,
-- cuisine,
-- rating,
-- rating_count,
-- cost as cost_for_two
-- from {{ref('stg_restaurants')}}

select 
restaurant_id, 
restaurant_name, 
city, cuisine, 
rating, 
rating_count, 
cost_for_two
from {{ ref('stg_restaurants') }}