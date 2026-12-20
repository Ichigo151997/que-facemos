create table public.activity_submissions (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  status text not null default 'pending' check (status in ('pending','accepted','rejected')),
  title text not null check (char_length(btrim(title)) between 2 and 120),
  organizer text not null check (char_length(btrim(organizer)) between 2 and 120),
  town text not null check (char_length(btrim(town)) between 2 and 120),
  venue text check (venue is null or char_length(venue) between 1 and 200),
  event_date date not null,
  event_time time,
  end_date date check (end_date is null or end_date >= event_date),
  source_url text not null check (char_length(source_url) between 9 and 1000 and source_url ~ '^https://[^[:space:]]+$'),
  contact_email text not null check (char_length(contact_email) between 5 and 254 and contact_email ~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$'),
  price_info text check (price_info is null or char_length(price_info) <= 120),
  description text check (description is null or char_length(description) <= 2000),
  poster_url text check (poster_url is null or (char_length(poster_url) <= 1000 and poster_url ~ '^https://[^[:space:]]+$')),
  poster_permission boolean not null default false,
  constraint qf_poster_permission check (poster_url is null or poster_permission),
  constraint qf_submission_unique unique (title,town,event_date,contact_email)
);
alter table public.activity_submissions enable row level security;
revoke all on public.activity_submissions from public, anon, authenticated;
grant insert (title,organizer,town,venue,event_date,event_time,end_date,source_url,contact_email,price_info,description,poster_url,poster_permission) on public.activity_submissions to anon, authenticated;
create policy activity_submission_insert_only on public.activity_submissions for insert to anon, authenticated with check (status='pending' and event_date>=current_date-1 and event_date<=current_date+730);
comment on table public.activity_submissions is 'Private moderation inbox for Que Facemos. Public roles can only submit proposals; cannot read, change or publish them.';
