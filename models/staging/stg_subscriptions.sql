select
    id as subscription_id,
    account_id,
    cast(started_at as timestamp) as started_at
from {{ source('raw', 'subscriptions') }}
