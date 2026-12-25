-- Daily challenge: best score per player and per day (UTC). Closed table, same rules as public.scores.
create table public.daily_scores (
  day date not null,
  id uuid not null,                 -- same browser secret as public.scores, never returned
  name text not null check (char_length(name) between 1 and 14),
  score integer not null check (score > 0),
  season smallint not null check (season between 0 and 3),
  up integer not null check (up between 0 and 86400),
  updated_at timestamptz not null default now(),
  primary key (day, id)
);
create index daily_scores_rank on public.daily_scores (day, score desc, updated_at);
alter table public.daily_scores enable row level security;
revoke all on public.daily_scores from anon, authenticated;

create function public.submit_daily(p_id uuid, p_day date, p_name text, p_score integer, p_season integer, p_up integer)
returns void language plpgsql security definer set search_path = '' as $$
declare
  v_name text := left(btrim(regexp_replace(coalesce(p_name, ''), '[\u0001-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', 'g')), 14);
  v_today date := (now() at time zone 'utc')::date;
begin
  if p_id is null or v_name = '' then raise exception 'invalid player'; end if;
  -- yesterday is accepted for a run that started before midnight
  if p_day is null or p_day not between v_today - 1 and v_today then raise exception 'invalid day'; end if;
  if p_score is null or p_up is null or p_score <= 0 or p_up not between 0 and 86400
     or p_score > 5000 + p_up * 400 then raise exception 'invalid score'; end if;
  insert into public.daily_scores as s (day, id, name, score, season, up)
  values (p_day, p_id, v_name, p_score, p_season, p_up)
  on conflict (day, id) do update set
    name = excluded.name,
    score = greatest(s.score, excluded.score),
    season = case when excluded.score > s.score then excluded.season else s.season end,
    up = case when excluded.score > s.score then excluded.up else s.up end,
    updated_at = case when excluded.score > s.score then now() else s.updated_at end;
  delete from public.daily_scores where day < v_today - 30;
end $$;

-- top 20 of the day, plus the caller's own row when it is further down
create function public.top_daily(p_id uuid, p_day date)
returns table (place bigint, name text, score integer, season smallint, up integer, me boolean)
language sql stable security definer set search_path = '' as $$
  select r.place, r.name, r.score, r.season, r.up, r.id is not distinct from p_id
  from (select s.*, row_number() over (order by s.score desc, s.updated_at) as place
        from public.daily_scores s where s.day = p_day) r
  where r.place <= 20 or r.id = p_id
  order by r.place;
$$;

revoke execute on function public.submit_daily(uuid, date, text, integer, integer, integer) from public;
revoke execute on function public.top_daily(uuid, date) from public;
grant execute on function public.submit_daily(uuid, date, text, integer, integer, integer) to anon, authenticated;
grant execute on function public.top_daily(uuid, date) to anon, authenticated;
