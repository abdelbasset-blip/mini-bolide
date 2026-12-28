-- General ranking: the first 100 players instead of 20, plus the caller's own row.
create or replace function public.top_scores(p_id uuid)
returns table (place bigint, name text, score integer, season smallint, up integer, me boolean)
language sql stable security definer set search_path = '' as $$
  select r.place, r.name, r.score, r.season, r.up, r.id is not distinct from p_id
  from (select s.*, row_number() over (order by s.score desc, s.updated_at) as place from public.scores s) r
  where r.place <= 100 or r.id = p_id
  order by r.place;
$$;
