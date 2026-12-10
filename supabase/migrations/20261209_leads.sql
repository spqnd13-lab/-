-- 홈페이지 상담 신청 접수함.
-- 익명(손님)은 INSERT만 가능하고 읽을 수 없습니다. 활성 직원만 조회·처리합니다.
BEGIN;

CREATE OR REPLACE FUNCTION public.hb_is_active_staff()
RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = ''
AS $$ SELECT EXISTS (SELECT 1 FROM public.hb_staff_memberships m
 WHERE m.user_id = (SELECT auth.uid()) AND m.active) $$;
REVOKE ALL ON FUNCTION public.hb_is_active_staff() FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.hb_is_active_staff() TO authenticated;

CREATE TABLE IF NOT EXISTS public.hb_leads (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source text NOT NULL CHECK (source IN ('arkone', 'homebiz')),
  kind text CHECK (kind IS NULL OR length(kind) <= 40),
  category text CHECK (category IS NULL OR length(category) <= 40),
  target text CHECK (target IS NULL OR length(target) <= 200),
  trade_type text CHECK (trade_type IS NULL OR length(trade_type) <= 20),
  price text CHECK (price IS NULL OR length(price) <= 80),
  preferred_time text CHECK (preferred_time IS NULL OR length(preferred_time) <= 40),
  client_name text NOT NULL CHECK (length(client_name) BETWEEN 1 AND 40),
  client_phone text NOT NULL CHECK (client_phone ~ '^01[016789][0-9]{7,8}$'),
  memo text CHECK (memo IS NULL OR length(memo) <= 1000),
  consent boolean NOT NULL CHECK (consent),
  status text NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'contacted', 'done', 'spam')),
  staff_memo text CHECK (staff_memo IS NULL OR length(staff_memo) <= 1000),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS hb_leads_new_first ON public.hb_leads (created_at DESC) WHERE status = 'new';

ALTER TABLE public.hb_leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.hb_leads FORCE ROW LEVEL SECURITY;

-- 손님: 접수만. 조회 정책이 없으므로 다른 사람의 신청은 읽을 수 없습니다.
CREATE POLICY hb_leads_insert_public ON public.hb_leads FOR INSERT TO anon, authenticated
 WITH CHECK (status = 'new' AND staff_memo IS NULL AND consent);
GRANT INSERT (source, kind, category, target, trade_type, price, preferred_time,
              client_name, client_phone, memo, consent) ON public.hb_leads TO anon, authenticated;

-- 직원: 조회와 처리상태 변경만. 삭제 정책은 없습니다.
CREATE POLICY hb_leads_read_staff ON public.hb_leads FOR SELECT TO authenticated
 USING (public.hb_is_active_staff());
CREATE POLICY hb_leads_update_staff ON public.hb_leads FOR UPDATE TO authenticated
 USING (public.hb_is_active_staff()) WITH CHECK (public.hb_is_active_staff());
GRANT SELECT ON public.hb_leads TO authenticated;
GRANT UPDATE (status, staff_memo) ON public.hb_leads TO authenticated;

COMMIT;
