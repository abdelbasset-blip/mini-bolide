-- Friends races: one row per player and per race; wins are worked out here, never sent by the game.
create table public.race_results (
  race text not null check (race ~ '^[a-z0-9]{4,12}$'),
  id uuid not null,                 -- same browser secret as public.scores, never returned
  name text not null check (char_length(name) between 1 and 14),
  ms integer not null check (ms between 55000 and 900000),
  at timestamptz not null default now(),
  primary key (race, id)
);
create index race_results_player on public.race_results (id, at desc);
alter table public.race_results enable row level security;
revoke all on public.race_results from anon, authenticated;

create function public.submit_race(p_id uuid, p_name text, p_race text, p_ms integer)
returns void language plpgsql security definer set search_path = '' as $$
declare v_name text := left(btrim(regexp_replace(coalesce(p_name, ''), '[\u0001-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', 'g')), 14);
begin
  if p_id is null or v_name = '' then raise exception 'invalid player'; end if;
  if p_race is null or p_race !~ '^[a-z0-9]{4,12}$' or p_ms is null or p_ms not between 55000 and 900000 then raise exception 'invalid race'; end if;
  if exists (select 1 from public.race_results r where r.race = p_race and r.id = p_id) then return; end if;
  -- a race lasts more than 55 s, has at most 8 players, and its results arrive together
  if exists (select 1 from public.race_results r where r.id = p_id and r.at > now() - interval '45 seconds')
     or (select count(*) from public.race_results r where r.race = p_race) >= 8
     or exists (select 1 from public.race_results r where r.race = p_race and r.at < now() - interval '1 day') then raise exception 'invalid race'; end if;
  insert into public.race_results (race, id, name, ms) values (p_race, p_id, v_name, p_ms) on conflict do nothing;
end $$;

-- top 20 by wins, then best time, plus the caller's own row; a win needs at least two finishers
create function public.top_races(p_id uuid)
returns table (place bigint, name text, wins bigint, races bigint, best integer, me boolean)
language sql stable security definer set search_path = '' as $$
  with r as (select q.*, rank() over (partition by q.race order by q.ms) as pos, count(*) over (partition by q.race) as n from public.race_results q),
  s as (select r.id, (array_agg(r.name order by r.at desc))[1] as name, count(*) filter (where r.pos = 1 and r.n > 1) as wins, count(*) as races, min(r.ms) as best from r group by r.id),
  t as (select s.*, row_number() over (order by s.wins desc, s.best, s.id) as place from s)
  select t.place, t.name, t.wins, t.races, t.best, t.id is not distinct from p_id
  from t where t.place <= 20 or t.id = p_id order by t.place;
$$;

revoke execute on function public.submit_race(uuid, text, text, integer) from public;
revoke execute on function public.top_races(uuid) from public;
grant execute on function public.submit_race(uuid, text, text, integer) to anon, authenticated;
grant execute on function public.top_races(uuid) to anon, authenticated;
