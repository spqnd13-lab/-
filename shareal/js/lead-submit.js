// 상담 신청을 Supabase에 저장합니다. 브라우저에는 공개 키만 두고, RLS가 접수(INSERT)만 허용합니다.
// 저장 성공 여부와 무관하게 호출한 쪽의 문자 안내는 계속 진행되어야 합니다.
(function (global) {
  var URL = 'https://bnciuadsqytgjqhqfwht.supabase.co/rest/v1/hb_leads';
  var KEY = 'sb_publishable_mRyXZfmbd8u-qOnTUKD72w_jsyoxqui';

  global.saveLead = function (lead) {
    var phone = String(lead.client_phone || '').replace(/\D/g, '');
    if (!/^01[016789]\d{7,8}$/.test(phone)) return Promise.resolve(false);
    var body = { consent: true, client_phone: phone };
    ['source', 'kind', 'category', 'target', 'trade_type', 'price', 'preferred_time',
     'client_name', 'memo'].forEach(function (k) {
      var v = lead[k];
      if (v != null && String(v).trim() !== '') body[k] = String(v).trim();
    });
    // 시간 초과에도 문자 안내가 막히지 않도록 8초에서 끊습니다.
    var stop = typeof AbortController === 'function' ? new AbortController() : null;
    var timer = stop && setTimeout(function () { stop.abort(); }, 8000);
    return fetch(URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: KEY,
        Authorization: 'Bearer ' + KEY,
        Prefer: 'return=minimal'
      },
      body: JSON.stringify(body),
      signal: stop ? stop.signal : undefined
    }).then(function (res) { return res.ok; }, function () { return false; })
      .then(function (ok) { if (timer) clearTimeout(timer); return ok; });
  };
})(window);
