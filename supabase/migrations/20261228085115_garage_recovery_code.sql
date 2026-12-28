-- Recovery code: one shared garage per code. Only a hash of the code is kept; the table is closed.
create table public.garages (
  code text primary key,            -- sha256 of the 12 character code, which only the player knows
  pid uuid not null,                -- the player's secret id, given back so that a new phone keeps the same ranking row
  name text not null default '' check (char_length(name) <= 14),
  nets jsonb not null default '{}', -- tickets earned minus spent, per device; the bank is their sum, so sending twice changes nothing
  cars smallint[] not null default '{0}',
  skins text[] not null default '{}',
  best integer not null default 0,
  info text not null default '' check (char_length(info) <= 100),
  updated_at timestamptz not null default now()
);
alter table public.garages enable row level security;
revoke all on public.garages from anon, authenticated;

create function public.sync_garage(p_id uuid, p_code text, p_new boolean, p_dev text, p_net integer, p_cars integer[], p_skins text[], p_best integer, p_info text, p_name text)
returns json language plpgsql security definer set search_path = '' as $$
declare
  v_code text := encode(sha256(convert_to(coalesce(p_code, ''), 'utf8')), 'hex');
  v_name text := left(btrim(regexp_replace(coalesce(p_name, ''), '[\u0001-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', 'g')), 14);
  g public.garages;
begin
  if p_id is null or p_new is null or coalesce(p_code, '') !~ '^[A-HJ-NP-Z2-9]{12}$' or coalesce(p_dev, '') !~ '^[a-z0-9]{10}$'
     or p_net is null or p_net not between -10000000 and 10000000 or p_best is null or p_best not between 0 and 100000000
     or p_cars is null or cardinality(p_cars) > 20 or p_skins is null or cardinality(p_skins) > 60 or char_length(coalesce(p_info, '')) > 100
     or exists (select 1 from unnest(p_cars) c where c is null or c not between 0 and 50)
     or exists (select 1 from unnest(p_skins) k where k is null or k !~ '^[ct][0-9]{1,2}$') then raise exception 'invalid garage'; end if;
  if p_new then insert into public.garages (code, pid) values (v_code, p_id); end if;
  select * into g from public.garages where code = v_code for update;
  if not found then return null; end if;
  if not g.nets ? p_dev and (select count(*) from jsonb_object_keys(g.nets)) >= 50 then raise exception 'too many devices'; end if;
  update public.garages u set
    nets = u.nets || jsonb_build_object(p_dev, p_net),
    cars = array(select distinct c from unnest(u.cars || p_cars::smallint[]) c order by c),
    skins = array(select distinct k from unnest(u.skins || p_skins) k order by k),
    info = case when p_best > u.best then coalesce(p_info, '') else u.info end,
    best = greatest(u.best, p_best),
    name = case when v_name = '' then u.name else v_name end,
    updated_at = now()
  where u.code = v_code returning * into g;
  return json_build_object('bank', (select sum(value::integer) from jsonb_each_text(g.nets)), 'cars', g.cars, 'skins', g.skins,
    'best', g.best, 'info', g.info, 'name', g.name, 'pid', g.pid);
end $$;

revoke execute on function public.sync_garage(uuid, text, boolean, text, integer, integer[], text[], integer, text, text) from public;
grant execute on function public.sync_garage(uuid, text, boolean, text, integer, integer[], text[], integer, text, text) to anon, authenticated;
