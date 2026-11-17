-- 매장 월별 실적(지난 달 실제 매출·지출). 웹 분석 보고서와 시나리오의 실제 구간에 쓴다.
create table public.monthly_records (
    store_id uuid not null references public.stores(id) on delete cascade,
    month date not null check (extract(day from month) = 1),
    sales bigint not null check (sales between 0 and 1000000000000),
    ingredient_cost bigint not null default 0 check (ingredient_cost between 0 and 1000000000000),
    fixed_cost bigint not null default 0 check (fixed_cost between 0 and 1000000000000),
    irregular_cost bigint not null default 0 check (irregular_cost between 0 and 1000000000000),
    created_at timestamptz not null default now(),
    primary key (store_id, month)
);

alter table public.monthly_records enable row level security;

revoke all on public.monthly_records from anon, authenticated;
grant select, insert, delete on public.monthly_records to authenticated;

create policy monthly_records_select on public.monthly_records for select to authenticated
using (exists (select 1 from public.stores s where s.id = store_id and s.user_id = (select auth.uid())));
create policy monthly_records_insert on public.monthly_records for insert to authenticated
with check (exists (select 1 from public.stores s where s.id = store_id and s.user_id = (select auth.uid())));
create policy monthly_records_delete on public.monthly_records for delete to authenticated
using (exists (select 1 from public.stores s where s.id = store_id and s.user_id = (select auth.uid())));
