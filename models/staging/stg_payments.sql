select
    id as payment_id,
    subscription_id,
    cast(amount as number(12,2)) as amount,
    upper(status) as status,
    cast(paid_at as date) as payment_date
from {{ source('raw', 'payments') }}
