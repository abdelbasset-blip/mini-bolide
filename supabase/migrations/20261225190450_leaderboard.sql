-- Shared leaderboard: one row per player. The table is closed; the game only calls the two functions.
create table public.scores (
  id uuid primary key,              -- random secret kept in the player's browser, never returned
  name text not null check (char_length(name) between 1 and 14),
  score integer not null check (score > 0),
  season smallint not null check (season between 0 and 3),
  up integer not null check (up between 0 and 86400),
  car smallint not null check (car between 0 and 4),
  updated_at timestamptz not null default now()
);
create index scores_rank on public.scores (score desc, updated_at);
alter table public.scores enable row level security;
revoke all on public.scores from anon, authenticated;

create function public.submit_score(p_id uuid, p_name text, p_score integer, p_season integer, p_up integer, p_car integer)
returns void language plpgsql security definer set search_path = '' as $$
declare v_name text := left(btrim(regexp_replace(coalesce(p_name, ''), '[\u0001-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', 'g')), 14);
begin
  if p_id is null or v_name = '' then raise exception 'invalid player'; end if;
  -- generous ceiling: the game cannot give more than about 300 points per second
  if p_score is null or p_up is null or p_score <= 0 or p_up not between 0 and 86400
     or p_score > 5000 + p_up * 400 then raise exception 'invalid score'; end if;
  insert into public.scores as s (id, name, score, season, up, car)
  values (p_id, v_name, p_score, p_season, p_up, p_car)
  on conflict (id) do update set
    name = excluded.name,
    score = greatest(s.score, excluded.score),
    season = case when excluded.score > s.score then excluded.season else s.season end,
    up = case when excluded.score > s.score then excluded.up else s.up end,
    car = case when excluded.score > s.score then excluded.car else s.car end,
    updated_at = case when excluded.score > s.score then now() else s.updated_at end;
end $$;

-- top 20, plus the caller's own row when it is further down
create function public.top_scores(p_id uuid)
returns table (place bigint, name text, score integer, season smallint, up integer, me boolean)
language sql stable security definer set search_path = '' as $$
  select r.place, r.name, r.score, r.season, r.up, r.id is not distinct from p_id
  from (select s.*, row_number() over (order by s.score desc, s.updated_at) as place from public.scores s) r
  where r.place <= 20 or r.id = p_id
  order by r.place;
$$;

revoke execute on function public.submit_score(uuid, text, integer, integer, integer, integer) from public;
revoke execute on function public.top_scores(uuid) from public;
grant execute on function public.submit_score(uuid, text, integer, integer, integer, integer) to anon, authenticated;
grant execute on function public.top_scores(uuid) to anon, authenticated;
