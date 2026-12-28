-- Friends races: three lengths. Old calls without p_len still work and mean the normal length.
alter table public.race_results add column len smallint not null default 2400 check (len in (1200, 2400, 3600));
alter table public.race_results drop constraint race_results_ms_check;
alter table public.race_results add constraint race_results_ms_check check (ms between len * 22 and 900000);

drop function public.submit_race(uuid, text, text, integer);
create function public.submit_race(p_id uuid, p_name text, p_race text, p_ms integer, p_len integer default 2400)
returns void language plpgsql security definer set search_path = '' as $$
declare v_name text := left(btrim(regexp_replace(coalesce(p_name, ''), '[\u0001-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', 'g')), 14);
begin
  if p_id is null or v_name = '' then raise exception 'invalid player'; end if;
  if p_race is null or p_race !~ '^[a-z0-9]{4,12}$' or p_len is null or p_len not in (1200, 2400, 3600)
     or p_ms is null or p_ms not between p_len * 22 and 900000 then raise exception 'invalid race'; end if;
  if exists (select 1 from public.race_results r where r.race = p_race and r.id = p_id) then return; end if;
  -- a race has one length and at most 8 players, and its results arrive together
  if exists (select 1 from public.race_results r where r.id = p_id and r.at > now() - interval '25 seconds')
     or (select count(*) from public.race_results r where r.race = p_race) >= 8
     or exists (select 1 from public.race_results r where r.race = p_race and (r.len <> p_len or r.at < now() - interval '1 day')) then raise exception 'invalid race'; end if;
  insert into public.race_results (race, id, name, ms, len) values (p_race, p_id, v_name, p_ms, p_len) on conflict do nothing;
end $$;

-- top 20 by wins, then best normal time, plus the caller's own row; best = normal, best_s = short, best_l = long
drop function public.top_races(uuid);
create function public.top_races(p_id uuid)
returns table (place bigint, name text, wins bigint, races bigint, best integer, best_s integer, best_l integer, me boolean)
language sql stable security definer set search_path = '' as $$
  with r as (select q.*, rank() over (partition by q.race order by q.ms) as pos, count(*) over (partition by q.race) as n from public.race_results q),
  s as (select r.id, (array_agg(r.name order by r.at desc))[1] as name, count(*) filter (where r.pos = 1 and r.n > 1) as wins, count(*) as races,
          min(r.ms) filter (where r.len = 2400) as best, min(r.ms) filter (where r.len = 1200) as best_s, min(r.ms) filter (where r.len = 3600) as best_l from r group by r.id),
  t as (select s.*, row_number() over (order by s.wins desc, s.best nulls last, s.id) as place from s)
  select t.place, t.name, t.wins, t.races, t.best, t.best_s, t.best_l, t.id is not distinct from p_id
  from t where t.place <= 20 or t.id = p_id order by t.place;
$$;

revoke execute on function public.submit_race(uuid, text, text, integer, integer) from public;
revoke execute on function public.top_races(uuid) from public;
grant execute on function public.submit_race(uuid, text, text, integer, integer) to anon, authenticated;
grant execute on function public.top_races(uuid) to anon, authenticated;
