-- 생일 선물 펀딩(가칭) 랜딩 페이지 · 프로토타입용 저장소 (2026-12-11)
-- 원칙: 표에는 바로 읽고 쓰지 못하게 막고(RLS 켜고 정책 없음), 아래 함수로만 드나들게 함

create extension if not exists pgcrypto with schema extensions;

-- 1. 랜딩: 시범 운영 소식 받기 신청
create table if not exists public.landing_signups (
  id bigint generated always as identity primary key,
  email text not null,
  source text,
  created_at timestamptz not null default now()
);
create unique index if not exists landing_signups_email_key on public.landing_signups (lower(email));

-- 2. 랜딩: 방문 · 버튼 누름 기록 (개인정보 없음)
create table if not exists public.landing_events (
  id bigint generated always as identity primary key,
  event text not null,
  label text,
  session_id text,
  referrer text,
  created_at timestamptz not null default now()
);

-- 3. 프로토타입: 펀딩 (주인공 화면 상태를 통째로 jsonb로 보관)
create table if not exists public.proto_fundings (
  code text primary key,
  host_key_hash text not null,
  host_nick text not null default '서진',
  data jsonb not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.landing_signups enable row level security;
alter table public.landing_events enable row level security;
alter table public.proto_fundings enable row level security;
revoke all on public.landing_signups, public.landing_events, public.proto_fundings from anon, authenticated;

-- 랜딩: 신청 저장
create or replace function public.landing_signup(p_email text, p_source text default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v_email text := lower(trim(coalesce(p_email, '')));
begin
  if length(v_email) > 254 or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('ok', false, 'reason', 'invalid');
  end if;
  insert into landing_signups (email, source) values (v_email, left(p_source, 60))
  on conflict ((lower(email))) do nothing;
  return jsonb_build_object('ok', true);
end $$;

-- 랜딩: 기록 저장
create or replace function public.landing_track(p_event text, p_label text default null,
  p_session text default null, p_referrer text default null)
returns void language plpgsql security definer set search_path = public as $$
begin
  if p_event is null or p_event !~ '^[a-z_]{1,30}$' then return; end if;
  insert into landing_events (event, label, session_id, referrer)
  values (p_event, left(p_label, 60), left(p_session, 40), left(p_referrer, 200));
end $$;

-- 프로토타입: 주인공이 펀딩을 만들거나 고침. 서버에만 있는 친구 신고(id < 0)는 지우지 않고 이어 붙임
create or replace function public.proto_save_funding(p_code text, p_key text, p_data jsonb, p_host_nick text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare
  v_row proto_fundings;
  v_hash text := encode(digest(coalesce(p_key, ''), 'sha256'), 'hex');
  v_in jsonb := p_data;
  v_extra jsonb;
  v_ver int;
begin
  if p_code !~ '^[A-Za-z0-9]{8,16}$' or length(coalesce(p_key, '')) < 16 or jsonb_typeof(p_data) <> 'object'
     or octet_length(p_data::text) > 200000 then
    return jsonb_build_object('ok', false, 'reason', 'invalid');
  end if;
  select * into v_row from proto_fundings where code = p_code for update;
  if not found then
    insert into proto_fundings (code, host_key_hash, host_nick, data)
    values (p_code, v_hash, coalesce(left(p_host_nick, 20), '서진'), v_in);
    return jsonb_build_object('ok', true, 'created', true);
  end if;
  if v_row.host_key_hash <> v_hash then
    return jsonb_build_object('ok', false, 'reason', 'forbidden');
  end if;
  select coalesce(jsonb_agg(r), '[]'::jsonb) into v_extra
  from jsonb_array_elements(coalesce(v_row.data->'reports', '[]'::jsonb)) r
  where (r->>'id')::numeric < 0
    and not exists (select 1 from jsonb_array_elements(coalesce(v_in->'reports', '[]'::jsonb)) x
                    where x->>'id' = r->>'id');
  v_ver := greatest(coalesce((v_row.data->>'_v')::int, 0), coalesce((v_in->>'_v')::int, 0));
  if jsonb_array_length(v_extra) > 0 then v_ver := v_ver + 1; end if;
  v_in := jsonb_set(v_in, '{reports}', coalesce(v_in->'reports', '[]'::jsonb) || v_extra);
  v_in := jsonb_set(v_in, '{_v}', to_jsonb(v_ver));
  update proto_fundings set data = v_in, updated_at = now(),
    host_nick = coalesce(left(p_host_nick, 20), host_nick) where code = p_code;
  return jsonb_build_object('ok', true, 'v', v_ver);
end $$;

-- 프로토타입: 주인공 화면용 전체 읽기 (키가 맞을 때만)
create or replace function public.proto_get_host(p_code text, p_key text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare v_row proto_fundings;
begin
  select * into v_row from proto_fundings where code = p_code;
  if not found or v_row.host_key_hash <> encode(digest(coalesce(p_key, ''), 'sha256'), 'hex') then
    return null;
  end if;
  return v_row.data;
end $$;

-- 프로토타입: 친구 화면용 읽기. 누가 얼마 냈는지는 빼고, 합계와 사람 수만 맞춘 신고 목록을 돌려줌
create or replace function public.proto_get_public(p_code text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  v_row proto_fundings;
  v_total bigint; v_n int; v_reports jsonb := '[]'::jsonb; i int;
begin
  select * into v_row from proto_fundings where code = p_code;
  if not found then return null; end if;
  select coalesce(sum((r->>'amount')::bigint), 0), count(*) into v_total, v_n
  from jsonb_array_elements(coalesce(v_row.data->'reports', '[]'::jsonb)) r
  where coalesce((r->>'excluded')::boolean, false) = false;
  for i in 1..v_n loop
    v_reports := v_reports || jsonb_build_object('id', -i, 'nick', '',
      'amount', case when i = v_n then v_total - (v_total / v_n) * (v_n - 1) else v_total / v_n end);
  end loop;
  return (v_row.data - 'reports' - '_v') || jsonb_build_object('reports', v_reports, 'hostNick', v_row.host_nick);
end $$;

-- 프로토타입: 친구의 "보냈어요" 알림 저장. 다 모이면 끝남으로 바꿈
create or replace function public.proto_add_report(p_code text, p_nick text, p_amount bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  v_row proto_fundings; v_data jsonb; v_id int; v_total bigint; v_target bigint;
begin
  if length(trim(coalesce(p_nick, ''))) = 0 or length(p_nick) > 10 or p_amount is null or p_amount <= 0 then
    return jsonb_build_object('ok', false, 'reason', 'invalid');
  end if;
  select * into v_row from proto_fundings where code = p_code for update;
  if not found then return jsonb_build_object('ok', false, 'reason', 'missing'); end if;
  v_data := v_row.data;
  v_target := coalesce((v_data->>'target')::bigint, 0);
  if v_data->>'status' in ('full', 'closed') or coalesce((v_data->>'paused')::boolean, false) then
    return jsonb_build_object('ok', false, 'reason', 'ended');
  end if;
  if p_amount > v_target then return jsonb_build_object('ok', false, 'reason', 'too_big'); end if;
  if jsonb_array_length(coalesce(v_data->'reports', '[]'::jsonb)) >= 200 then
    return jsonb_build_object('ok', false, 'reason', 'too_many');
  end if;
  select coalesce(min((r->>'id')::int), 0) - 1 into v_id
  from jsonb_array_elements(coalesce(v_data->'reports', '[]'::jsonb)) r where (r->>'id')::numeric < 0;
  v_id := least(v_id, -1);
  v_data := jsonb_set(v_data, '{reports}', coalesce(v_data->'reports', '[]'::jsonb) ||
    jsonb_build_array(jsonb_build_object('id', v_id, 'nick', trim(p_nick), 'amount', p_amount)));
  select coalesce(sum((r->>'amount')::bigint), 0) into v_total
  from jsonb_array_elements(v_data->'reports') r where coalesce((r->>'excluded')::boolean, false) = false;
  if v_target > 0 and v_total >= v_target then
    v_data := v_data || jsonb_build_object('status', 'full', 'endedAt', to_char(now() at time zone 'Asia/Seoul', 'YYYY-MM-DD'));
  end if;
  v_data := jsonb_set(v_data, '{_v}', to_jsonb(coalesce((v_data->>'_v')::int, 0) + 1));
  update proto_fundings set data = v_data, updated_at = now() where code = p_code;
  return jsonb_build_object('ok', true);
end $$;

revoke all on function public.landing_signup(text, text), public.landing_track(text, text, text, text),
  public.proto_save_funding(text, text, jsonb, text), public.proto_get_host(text, text),
  public.proto_get_public(text), public.proto_add_report(text, text, bigint) from public;
grant execute on function public.landing_signup(text, text), public.landing_track(text, text, text, text),
  public.proto_save_funding(text, text, jsonb, text), public.proto_get_host(text, text),
  public.proto_get_public(text), public.proto_add_report(text, text, bigint) to anon, authenticated;
