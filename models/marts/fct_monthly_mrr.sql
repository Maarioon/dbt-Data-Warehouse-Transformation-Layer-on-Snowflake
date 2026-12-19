with subscriptions as (
    select * from {{ ref('stg_subscriptions') }}
),
payments as (
    select * from {{ ref('int_successful_payments') }}
)
select
    s.account_id,
    date_trunc('month', p.payment_date) as mrr_month,
    sum(p.amount) as total_mrr
from subscriptions s
join payments p on s.subscription_id = p.subscription_id
group by 1, 2
